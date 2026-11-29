# GDIE: Global Development Indicators Explorer

World Bank development indicators in **PostgreSQL**, a **Streamlit** dashboard, and a machine-learning study run in **Jupyter notebooks**.

[Open the live GDIE Streamlit app](https://gdie-global-development-indicators-explorer.streamlit.app/life_expectancy).

## Local setup

Use Python 3.11 or newer and a running PostgreSQL server with an empty `gdie`
database. The included models and tests were verified with Python 3.14 and PostgreSQL 17.

```powershell
# Windows PowerShell, from the project root
py -m venv .venv-win
$python = ".\.venv-win\Scripts\python.exe"
& $python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate`,
then run `python -m pip install -r requirements.txt` and `cp .env.example .env`.
Set `DATABASE_URL` in `.env` using your PostgreSQL host, port, user, password,
and database. An existing shell variable takes precedence over `.env`.

From the root, run `python -m jupyterlab` (on Windows, `& $python -m jupyterlab`)
and execute notebooks 01 and 02 in order. Notebook 01 requires Internet access to
the World Bank API. For the full analysis, run notebook 03, export both models,
then run notebooks 04 and 05.

```powershell
# Windows PowerShell, after notebooks 01 and 02
& $python -m gdie.train --dashboard-only
& $python -m streamlit run app.py --server.address 127.0.0.1
```

On macOS or Linux, run the same commands with `python` in place of `& $python`.
Open the [local dashboard](http://127.0.0.1:8501). Run `python -m gdie.train`
after notebook 03 to export both model files.

## Notebooks (one per ML stage)

| Notebook | Stage | What it does | Writes to |
|---|---|---|---|
| `01_problem_and_data_collection` | 1 | defines both ML problems, creates tables, downloads World Bank data, checks coverage | `countries`, 5 category tables |
| `02_data_preprocessing` | 2 | cleaning, log transforms, scaling, feature engineering, time-ordered splits | `ml_examples` |
| `03_model_development` | 3 | model selection, training, time-aware hyperparameter tuning | `ml_model_selection` |
| `04_model_evaluation` | 4 | validation, retrospective tests on later years, metrics, robustness | (reports only) |
| `05_country_groups` | extra | k-means country groups, stability checks | (reports only) |

The explorer and country groups need notebook 01. Life-expectancy evaluation
also needs the modelling table from notebook 02 and the saved OLS model.

## Saved models

| Artifact | Model | Used by |
|---|---|---|
| `models/life_expectancy_ols.pkl` | Ordinary least squares with nine inputs | The dashboard forecast calculator and evaluation |
| `models/life_expectancy_selected.pkl` | Random Forest with eleven inputs in the included run | The research comparison in notebook 04 |

Each file contains a fitted scikit-learn pipeline and metadata. The imputer,
scaler and estimator were fitted on 3,253 country-years with target years
2001–2015. The Random Forest adds the previous change in life expectancy and
log under-five mortality. The dashboard keeps its original OLS model, which
uses the inputs available in the calculator. Country groups are fitted per
snapshot and group count when explored.

For an engineered input DataFrame `rows`, use
`pipeline, metadata = load_model(path)` from `gdie.artifacts`, then call
`gdie.ml.predict(pipeline, rows, metadata["features"])`. The pipeline alone
predicts the change in life expectancy. The helper returns the predicted level.
The metadata also records dependency versions, feature order, target years,
and the training-data fingerprint. Install the pinned scikit-learn version and
load pickle files only from a trusted source. Re-export after rebuilding or
changing the training data.

### Retrospective mean absolute error (years)

| Target years | No-change baseline | Dashboard OLS | Selected Random Forest |
|---|---:|---:|---:|
| 2016–2019 | 0.385 | 0.298 | 0.262 |
| 2020–2022 | 1.140 | 1.163 | 1.140 |

## Tests

Install `requirements-dev.txt` and run `python -m pytest -q`.
Set `TEST_DATABASE_URL` to a scratch PostgreSQL database to enable the
integration test. The test creates its own temporary schema inside that
database and removes it after the run. GitHub Actions runs the suite with
PostgreSQL 17.

## Database

| Table | Content |
|---|---|
| `countries` | ISO3 code, name, region, income group |
| `economy_data`, `health_data`, `education_data`, `technology_data`, `demographics_data` | one row per country and year, one column per indicator, plus source and update time |
| `ml_examples` | modelling table (year *t* indicators, life expectancy in *t + 1*, time split) |
| `ml_model_selection` | candidate models, tuned settings, scores, selected model |

Table definitions are in `database/`. To add an indicator, add a column in its SQL file and one line in `gdie/config.py`.

## Layout

```
notebooks/    the data and ML workflow (all stage code)
app.py        dashboard entry point
app_pages/    one file per dashboard page
gdie/         small shared package: config, db, data loading, ML functions used by the dashboard
database/     CREATE TABLE files
tests/        unit tests (pip install pytest; set DATABASE_URL to include the database test)
```

## Life-expectancy model

- **Task:** predict life expectancy in year *t + 1* from indicators and life expectancy in year *t*
- **Model:** ordinary least squares on the *change*; compared with Ridge, Lasso, random forest and gradient boosting in notebook 03
- **Baseline:** next year equals this year
- **Splits by target year:** train 2001-2012, validation 2013-2015, test 2016-2019, shock 2020-2022

## Limitations

- Test years were inspected during earlier work: results are **retrospective**, not an untouched test
- World Bank values can be revised and publication dates are not stored
- Income groups are current classifications; adult literacy is mostly missing
- Coefficients are associations, not causal effects
- Dashboard multi-year projections repeat a one-year model and are illustrative only

## Data source

World Bank, World Development Indicators (CC BY 4.0), https://data.worldbank.org
