"""Read data from PostgreSQL as pandas DataFrames."""
import pandas as pd

from gdie.config import CATEGORIES, ML_COLUMNS
from gdie.db import connect

META = ["iso3", "country", "region", "income_group"]


def load_long() -> pd.DataFrame:
    """One row per country, indicator and year, read from the five category tables."""
    frames = []
    with connect() as conn:
        for cat in CATEGORIES.values():
            columns = list(cat["metrics"])
            rows = conn.execute(
                f"""SELECT c.iso3_code AS iso3, c.country_name AS country, c.region_name AS region,
                           c.income_group_name AS income_group, d.observation_year AS year,
                           d.last_updated_at, {', '.join('d.' + c for c in columns)}
                    FROM {cat['table']} d JOIN countries c USING (country_id)"""
            ).fetchall()
            if not rows:
                continue
            wide = pd.DataFrame(rows)
            long = wide.melt(id_vars=META + ["year", "last_updated_at"], value_vars=columns,
                             var_name="key", value_name="value").dropna(subset=["value"])
            long["category"] = cat["title"]
            long["indicator"] = long["key"].map({k: m["label"] for k, m in cat["metrics"].items()})
            long["code"] = long["key"].map({k: m["code"] for k, m in cat["metrics"].items()})
            frames.append(long)
    columns = META + ["category", "key", "indicator", "code", "year", "value", "last_updated_at"]
    if not frames:
        return pd.DataFrame(columns=columns)
    df = pd.concat(frames, ignore_index=True)[columns]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["year"] = df["year"].astype(int)
    return df


def load_panel() -> pd.DataFrame:
    """One row per country and year with the model indicators as columns (short ML names)."""
    long = load_long()
    if long.empty:
        raise RuntimeError("The database has no data. Run notebook 01 first.")
    wide = (long[long["key"].isin(ML_COLUMNS)]
            .pivot(index=META + ["year"], columns="key", values="value").reset_index())
    wide.columns.name = None
    wide = wide.rename(columns=ML_COLUMNS)
    for name in ML_COLUMNS.values():  # keep every column even if it has no data
        if name not in wide:
            wide[name] = float("nan")
    return wide


def load_examples() -> pd.DataFrame:
    """The modelling table created by notebook 02, with country details."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT c.iso3_code AS iso3, c.country_name AS country, c.region_name AS region,
                      c.income_group_name AS income_group, e.*
               FROM ml_examples e JOIN countries c USING (country_id)
               ORDER BY c.iso3_code, e.input_year"""
        ).fetchall()
    if not rows:
        raise RuntimeError("Table ml_examples is empty. Run notebook 02 first.")
    return pd.DataFrame(rows).drop(columns=["country_id", "created_at"])


def load_selection() -> dict | None:
    """Return the winner of the most recent completed model-selection run."""
    with connect() as conn:
        return conn.execute(
            """SELECT model_name, feature_set, params, cv_mae, validation_mae
               FROM ml_model_selection WHERE is_selected
               ORDER BY selection_id DESC LIMIT 1"""
        ).fetchone()


def last_update():
    with connect() as conn:
        row = conn.execute(
            """SELECT MAX(t) AS t FROM (
                 SELECT MAX(last_updated_at) AS t FROM economy_data UNION ALL
                 SELECT MAX(last_updated_at) FROM health_data UNION ALL
                 SELECT MAX(last_updated_at) FROM education_data UNION ALL
                 SELECT MAX(last_updated_at) FROM technology_data UNION ALL
                 SELECT MAX(last_updated_at) FROM demographics_data) x"""
        ).fetchone()
    return row["t"]
