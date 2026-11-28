"""Machine-learning functions used by the dashboard (and re-used by the notebooks).

Life-expectancy model: ordinary least squares on the *change* in life expectancy.
For a country-year t the model sees indicators and life expectancy in year t and predicts
the change to year t + 1:  estimate = life_expectancy(t) + predicted change.
The baseline is "no change": estimate = life_expectancy(t).
"""
import math

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Lasso, LinearRegression, Ridge
from sklearn.metrics import silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from gdie.config import BASE_INPUTS, CLUSTER_FEATURES, EVAL_PERIODS, FIT_SPLITS, SEED, SNAPSHOTS


def add_logs(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["log_gdp_per_capita"] = np.log(df["gdp_per_capita"].where(df["gdp_per_capita"] > 0))
    df["log_population"] = np.log(df["population"].where(df["population"] > 0))
    return df


# Model
def make_model(estimator=None):
    """Median imputation and scaling are learned from the training rows only."""
    return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                         StandardScaler(), LinearRegression() if estimator is None else estimator)


def study_estimator(name: str, params: dict):
    """Build the estimator for a model-selection result."""
    estimators = {
        "OLS": (LinearRegression, {}),
        "Ridge": (Ridge, {}),
        "Lasso": (Lasso, {"max_iter": 10000}),
        "RandomForest": (RandomForestRegressor, {"n_estimators": 200, "random_state": SEED, "n_jobs": -1}),
        "HistGradientBoosting": (HistGradientBoostingRegressor, {"random_state": SEED}),
    }
    estimator, defaults = estimators[name]
    return estimator(**(defaults | params))


def fit(train: pd.DataFrame, inputs: list[str] = BASE_INPUTS, estimator=None):
    model = make_model(estimator)
    model.fit(train[inputs], train["actual"] - train["life_expectancy"])
    return model


def predict(model, rows: pd.DataFrame, inputs: list[str] = BASE_INPUTS) -> np.ndarray:
    return rows["life_expectancy"].to_numpy() + model.predict(rows[inputs])


def training_rows(examples: pd.DataFrame) -> pd.DataFrame:
    return examples[examples["split"].isin(FIT_SPLITS)]


# Calculator
RAW_FIELDS = ["gdp_per_capita", "gdp_growth", "literacy_rate", "secondary_enrollment",
              "internet_users", "electricity_access", "fertility_rate", "population"]


def to_row(raw: dict, life_expectancy: float) -> pd.DataFrame:
    """One model input row from friendly values. Missing (None/NaN) values are imputed."""
    values = {k: (np.nan if raw.get(k) is None else float(raw[k])) for k in RAW_FIELDS}
    row = add_logs(pd.DataFrame([values]))
    row["life_expectancy"] = float(life_expectancy)
    return row


def project(model, raw: dict, life_expectancy: float, years: int) -> list[float]:
    """Repeat the one-year model, holding the other indicators fixed (illustrative only)."""
    path, current = [], float(life_expectancy)
    for _ in range(years):
        current = float(predict(model, to_row(raw, current))[0])
        if not math.isfinite(current):
            raise ValueError("The model could not produce a finite estimate for these inputs.")
        path.append(current)
    return path


# Evaluation
KEEP = ["iso3", "country", "region", "income_group", "input_year", "target_year", "actual"]


def metrics(actual, predicted) -> dict:
    error = np.asarray(predicted, dtype=float) - np.asarray(actual, dtype=float)
    return {"n": len(error), "mae": float(np.mean(np.abs(error))),
            "rmse": float(np.sqrt(np.mean(error**2))), "bias": float(np.mean(error))}


def evaluate(examples: pd.DataFrame, model=None) -> pd.DataFrame:
    """Predictions for each test period: `model`, `model_no_literacy` and `baseline`."""
    train = training_rows(examples)
    if len(train) < 20:
        raise ValueError("Not enough training rows. Run notebook 02 first.")
    no_literacy = [c for c in BASE_INPUTS if c != "literacy_rate"]
    full = fit(train) if model is None else model
    reduced = fit(train, no_literacy)
    parts = []
    for period, split in EVAL_PERIODS.items():
        rows = examples[examples["split"] == split]
        if rows.empty:
            continue
        part = rows[KEEP].copy()
        part["period"] = period
        part["baseline"] = rows["life_expectancy"].to_numpy()
        part["model"] = predict(full, rows)
        part["model_no_literacy"] = predict(reduced, rows, no_literacy)
        parts.append(part)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(
        columns=[*KEEP, "period", "baseline", "model", "model_no_literacy"]
    )


def error_table(df: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Model vs baseline errors, overall or grouped by a column (e.g. income_group)."""
    groups = [("All", df)] if by is None else list(df.groupby(by, dropna=False))
    rows = []
    for name, g in groups:
        m, b = metrics(g["actual"], g["model"]), metrics(g["actual"], g["baseline"])
        rows.append({by or "group": "Unknown" if pd.isna(name) else name, "n": m["n"],
                     "countries": g["iso3"].nunique(), "model_mae": m["mae"], "baseline_mae": b["mae"],
                     "model_rmse": m["rmse"], "baseline_rmse": b["rmse"]})
    return pd.DataFrame(rows)


def bootstrap_mae_difference(df: pd.DataFrame, repeats: int = 1000, seed: int = SEED):
    """95% interval for (model MAE - baseline MAE), resampling whole countries.

    Negative favours the model. Shows variation across the selected countries only;
    it is not a forecast interval.
    """
    diff = (df["actual"] - df["model"]).abs() - (df["actual"] - df["baseline"]).abs()
    per_country = diff.groupby(df["iso3"]).agg(["sum", "count"]).to_numpy()
    if len(per_country) < 2:
        return None
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(repeats):
        sample = per_country[rng.integers(0, len(per_country), len(per_country))]
        estimates.append(sample[:, 0].sum() / sample[:, 1].sum())
    low, high = np.quantile(estimates, [0.025, 0.975])
    return float(low), float(high)


# Country groups
def snapshot(panel: pd.DataFrame, year: int) -> pd.DataFrame:
    """Average each indicator over a 3-year window; keep countries with every feature."""
    start, end = SNAPSHOTS[year]
    window = add_logs(panel[panel["year"].between(start, end)])
    data = window.groupby(["iso3", "country", "region", "income_group"], dropna=False)[CLUSTER_FEATURES].mean()
    return data.reset_index().dropna(subset=CLUSTER_FEATURES).reset_index(drop=True)


def silhouette_scores(data: pd.DataFrame, ks=range(2, 9)) -> pd.Series:
    x = StandardScaler().fit_transform(data[CLUSTER_FEATURES])
    return pd.Series({k: silhouette_score(x, KMeans(k, n_init=20, random_state=SEED).fit_predict(x))
                      for k in ks}, name="silhouette")


def best_k(scores: pd.Series, low: int = 3, high: int = 5) -> int:
    return int(scores.loc[low:high].idxmax())


def cluster(data: pd.DataFrame, k: int) -> pd.DataFrame:
    """Add `group` (1 = lowest average life expectancy) and two PCA coordinates for plotting."""
    x = StandardScaler().fit_transform(data[CLUSTER_FEATURES])
    labels = KMeans(k, n_init=20, random_state=SEED).fit_predict(x)
    order = data.groupby(labels)["life_expectancy"].mean().sort_values().index
    rank = {old: new + 1 for new, old in enumerate(order)}
    out = data.copy()
    out["group"] = [rank[label] for label in labels]
    out[["pca1", "pca2"]] = PCA(n_components=2, random_state=SEED).fit_transform(x)
    return out
