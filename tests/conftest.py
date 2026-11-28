import numpy as np
import pandas as pd
import pytest

from gdie.config import ML_COLUMNS


@pytest.fixture
def panel() -> pd.DataFrame:
    """Small made-up country-year table (for testing code only, never real data)."""
    rng = np.random.default_rng(0)
    rows = []
    for i in range(40):
        gdp = 500 * 1.3 ** (i % 12)
        life = 50 + 1.5 * (i % 12)
        for year in range(2000, 2023):
            life += 0.2 + rng.normal(0, 0.1)
            rows.append({
                "iso3": f"C{i:02d}", "country": f"Country {i}",
                "region": "Region A" if i % 2 else "Region B",
                "income_group": "High income" if i % 3 else "Low income", "year": year,
                "gdp_per_capita": gdp * 1.02 ** (year - 2000), "gdp_growth": rng.normal(2, 1),
                "life_expectancy": life, "child_mortality": 100 - 3 * (i % 12),
                "literacy_rate": np.nan if i % 4 else 80.0,
                "secondary_enrollment": 40 + 4 * (i % 12),
                "internet_users": min(100, (year - 2000) * 3 + i % 12),
                "electricity_access": 60 + i % 40, "population": 1e6 * (1 + i),
                "fertility_rate": 5 - 0.3 * (i % 12),
            })
    meta = ["iso3", "country", "region", "income_group", "year"]
    return pd.DataFrame(rows)[meta + list(ML_COLUMNS.values())]


@pytest.fixture
def examples(panel) -> pd.DataFrame:
    """Modelling table built the same way as notebook 02 (pairs year t with t + 1)."""
    from gdie.config import SPLITS
    from gdie.ml import add_logs

    x = add_logs(panel)
    x["log_child_mortality"] = np.log(x["child_mortality"])
    prev = x[["iso3", "year", "life_expectancy"]].assign(year=lambda d: d["year"] + 1)
    prev = prev.rename(columns={"life_expectancy": "le_prev"})
    nxt = x[["iso3", "year", "life_expectancy"]].assign(year=lambda d: d["year"] - 1)
    nxt = nxt.rename(columns={"life_expectancy": "actual"})
    ex = x.merge(nxt, on=["iso3", "year"]).merge(prev, on=["iso3", "year"], how="left")
    ex["life_expectancy_change_prev"] = ex["life_expectancy"] - ex["le_prev"]
    ex = ex.rename(columns={"year": "input_year"})
    ex["target_year"] = ex["input_year"] + 1
    ex["split"] = ex["target_year"].map(
        lambda y: next((n for n, (a, b) in SPLITS.items() if a <= y <= b), "later"))
    return ex.reset_index(drop=True)
