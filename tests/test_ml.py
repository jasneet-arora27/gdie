import numpy as np

from gdie import ml
from gdie.artifacts import DASHBOARD_FILE, MODEL_DIR, SELECTED_FILE, load_model, save_model, training_digest
from gdie.config import BASE_INPUTS, SPLITS


def test_splits_are_in_time_order():
    spans = list(SPLITS.values())
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:]))


def test_examples_pair_year_t_with_next_year(panel, examples):
    assert (examples["target_year"] == examples["input_year"] + 1).all()
    row = examples.iloc[0]
    expected = panel[(panel.iso3 == row.iso3) & (panel.year == row.target_year)].life_expectancy.iloc[0]
    assert row["actual"] == expected


def test_fit_uses_only_fit_splits(examples):
    rows = ml.training_rows(examples)
    assert set(rows["split"]) == {"train", "validation"}
    assert rows["target_year"].max() == 2015


def test_model_predicts_finite_values_and_imputes_missing(examples):
    model = ml.fit(ml.training_rows(examples))
    rows = examples.head(5).copy()
    rows["literacy_rate"] = np.nan
    assert np.isfinite(ml.predict(model, examples)).all()
    assert np.isfinite(ml.predict(model, rows)).all()


def test_saved_model_preserves_predictions_and_training_metadata(tmp_path, examples):
    path = tmp_path / "life_expectancy_ols.pkl"
    save_model(path, examples, "OLS", "base", {})
    saved, metadata = load_model(path)
    train = ml.training_rows(examples)
    np.testing.assert_allclose(ml.predict(saved, examples), ml.predict(ml.fit(train), examples))
    assert metadata["target_years"] == [2001, 2015]
    assert metadata["features"] == BASE_INPUTS
    assert metadata["training_rows"] == len(train)
    assert metadata["training_digest"] == training_digest(train.iloc[::-1], BASE_INPUTS)
    changed = train.copy()
    changed["actual"] += 1.0
    assert training_digest(changed, BASE_INPUTS) != metadata["training_digest"]


def test_included_models_can_predict(examples):
    for name in (DASHBOARD_FILE, SELECTED_FILE):
        model, metadata = load_model(MODEL_DIR / name)
        assert np.isfinite(ml.predict(model, examples.head(), metadata["features"])).all()


def test_project_one_step_per_year(examples):
    model = ml.fit(ml.training_rows(examples))
    raw = {"gdp_per_capita": 5000, "gdp_growth": 2, "literacy_rate": None, "secondary_enrollment": 80,
           "internet_users": 50, "electricity_access": 95, "fertility_rate": 2.1, "population": 5e7}
    path = ml.project(model, raw, 70.0, 5)
    assert len(path) == 5 and np.isfinite(path).all()


def test_metrics():
    m = ml.metrics([10, 20], [11, 18])
    assert m["n"] == 2 and m["mae"] == 1.5 and abs(m["rmse"] - np.sqrt(2.5)) < 1e-12 and m["bias"] == -0.5


def test_evaluate_scores_all_methods_on_same_rows(examples):
    preds = ml.evaluate(examples)
    assert set(preds["period"]) == {"2016-2019", "2020-2022"}
    assert preds[["actual", "baseline", "model", "model_no_literacy"]].notna().all().all()
    assert preds.groupby("period").target_year.min().to_dict() == {"2016-2019": 2016, "2020-2022": 2020}


def test_evaluation_without_held_out_rows(examples):
    assert ml.evaluate(ml.training_rows(examples)).empty


def test_error_table_and_bootstrap(examples):
    preds = ml.evaluate(examples)
    assert ml.error_table(preds, "income_group")["n"].sum() == len(preds)
    part = preds[preds["period"] == "2016-2019"]
    a, b = ml.bootstrap_mae_difference(part, repeats=100), ml.bootstrap_mae_difference(part, repeats=100)
    assert a == b and a[0] <= a[1]


def test_clustering(panel):
    panel.loc[panel.iso3 == "C01", "child_mortality"] = np.nan
    data = ml.snapshot(panel, 2010)
    assert "C01" not in set(data.iso3) and len(data) == 39
    result = ml.cluster(data, 3)
    means = result.groupby("group").life_expectancy.mean()
    assert list(means.index) == [1, 2, 3] and means.is_monotonic_increasing
    assert 3 <= ml.best_k(ml.silhouette_scores(data)) <= 5
