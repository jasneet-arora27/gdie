import plotly.express as px
import psycopg
import streamlit as st

from gdie import ml
from gdie.artifacts import DASHBOARD_FILE, MODEL_DIR, load_model, training_digest
from gdie.config import CLUSTER_FEATURES, SNAPSHOTS
from gdie.data import load_examples
from app_pages.common import header, panel


@st.cache_resource(show_spinner="Loading the saved forecast model.")
def dashboard_model(modified_at: int):
    return load_model(MODEL_DIR / DASHBOARD_FILE)


@st.cache_data(ttl="10m", show_spinner="Evaluating the saved model.")
def results(modified_at: int):
    rows = load_examples()
    pipeline, metadata = dashboard_model(modified_at)
    if training_digest(ml.training_rows(rows), metadata["features"]) != metadata["training_digest"]:
        raise ValueError("Training data changed. Run python -m gdie.train --dashboard-only, then reload.")
    return ml.evaluate(rows, pipeline)


@st.cache_data(ttl="10m", show_spinner="Preparing country indicators.")
def groups(year: int):
    return ml.snapshot(panel(), year)


@st.cache_data(ttl="10m", show_spinner="Comparing group counts.")
def group_scores(table):
    return ml.silhouette_scores(table)


def show_evaluation(modified_at, metadata):
    train_years = metadata["target_years"]
    st.write(
        "**Model:** ordinary least squares predicts the *change* in life expectancy from one year to the next, "
        "using that year's development indicators and life expectancy. "
        "**Baseline:** next year equals this year. "
        f"**Training:** {metadata['training_rows']:,} country-years with target years "
        f"{train_years[0]}–{train_years[1]}."
    )
    try:
        preds = results(modified_at)
    except ValueError as error:
        st.info(str(error))
        return
    except (RuntimeError, psycopg.Error):
        st.info("Evaluation data unavailable. Check PostgreSQL and run notebooks 01 and 02.")
        return
    if preds.empty:
        st.info("No country-years are available for the evaluation periods.")
        return
    period = st.selectbox("Evaluation period", sorted(preds["period"].unique()))
    part = preds[preds["period"] == period]

    overall = ml.error_table(part)
    st.dataframe(overall.rename(columns={"group": "Rows", "n": "Country-years", "countries": "Countries",
                                         "model_mae": "Model MAE", "baseline_mae": "Baseline MAE",
                                         "model_rmse": "Model RMSE", "baseline_rmse": "Baseline RMSE"}).round(3),
                 hide_index=True, width="stretch")
    st.caption("MAE and RMSE are in years (lower is better). Both methods are scored on the same country-years.")
    interval = ml.bootstrap_mae_difference(part)
    if interval:
        st.write(f"MAE difference (model − baseline), 95% interval across countries: "
                 f"**{interval[0]:.3f} to {interval[1]:.3f} years** (negative favours the model).")
    no_literacy = (part["actual"] - part["model_no_literacy"]).abs().mean()
    st.caption(f"Without adult literacy (mostly missing), model MAE is {no_literacy:.3f} years.")

    with st.expander("By income group"):
        st.dataframe(ml.error_table(part, "income_group").round(3), hide_index=True, width="stretch")
        st.caption("Income groups are current World Bank classifications, not historical ones.")
    with st.expander("By region"):
        st.dataframe(ml.error_table(part, "region").round(3), hide_index=True, width="stretch")
    with st.expander("By year"):
        st.dataframe(ml.error_table(part, "target_year").round(3), hide_index=True, width="stretch")

    names = part[["iso3", "country"]].drop_duplicates().sort_values("country")
    iso3 = st.selectbox("Country", names["iso3"].tolist(), format_func=dict(zip(names["iso3"], names["country"])).get)
    st.line_chart(part[part["iso3"] == iso3].sort_values("target_year"),
                  x="target_year", y=["actual", "model", "baseline"], y_label="Life expectancy (years)")
    st.info("These test years were examined during development, so results are retrospective rather than an "
            "untouched test. World Bank values can be revised, and publication dates are not stored.")


# Forecast calculator
FIELDS = {  # key: (label, minimum, maximum, step)
    "gdp_per_capita": ("GDP per capita (constant 2015 US$)", 1.0, None, 100.0),
    "gdp_growth": ("GDP growth (%)", None, None, 0.1),
    "literacy_rate": ("Adult literacy (%)", 0.0, 100.0, 0.1),
    "secondary_enrollment": ("Secondary enrolment (% gross)", 0.0, None, 0.1),
    "internet_users": ("Internet users (%)", 0.0, 100.0, 0.1),
    "electricity_access": ("Electricity access (%)", 0.0, 100.0, 0.1),
    "fertility_rate": ("Fertility (births per woman)", 0.0, None, 0.1),
    "population_millions": ("Population (millions)", 0.000001, None, 0.1),
}

def show_calculator(model):
    data = panel().dropna(subset=["life_expectancy"])
    if data.empty:
        st.info("No country has a reported life expectancy in the loaded data.")
        return
    names = data[["iso3", "country"]].drop_duplicates().sort_values("country")
    options = names["iso3"].tolist()
    iso3 = st.selectbox("Country", options, index=options.index("IND") if "IND" in options else 0,
                        format_func=dict(zip(names["iso3"], names["country"])).get, key="calc_country")
    history = data[data["iso3"] == iso3].sort_values("year")
    record = history.iloc[-1]
    start_year = int(record["year"])
    st.caption(f"Forecasts start after {start_year}, the latest year with a reported life expectancy for this country.")
    horizon = st.number_input("Years ahead", min_value=1, max_value=2100 - int(start_year), value=5)

    st.markdown("**Starting values** (leave blank to use the typical training value)")
    columns = st.columns(2)
    inputs = {}
    start_le = st.number_input("Life expectancy in the starting year (years)", min_value=0.0,
                               value=float(record["life_expectancy"]), step=0.1, key=f"le_{iso3}_{start_year}")
    for i, (key, (text, low, high, step)) in enumerate(FIELDS.items()):
        source = "population" if key == "population_millions" else key
        value = record[source]
        if key == "population_millions" and value == value:
            value = value / 1e6
        inputs[key] = columns[i % 2].number_input(
            text, min_value=low, max_value=high, step=step, key=f"{key}_{iso3}_{start_year}",
            value=None if value != value else float(value), placeholder="typical value")
    millions = inputs.pop("population_millions")
    raw = {**inputs, "population": None if millions is None else millions * 1e6}

    path = ml.project(model, raw, start_le, int(horizon))
    years = list(range(start_year + 1, start_year + int(horizon) + 1))
    st.metric(f"Estimated life expectancy in {years[-1]}", f"{path[-1]:.1f} years", border=True)
    chart = px.line(x=[start_year, *years], y=[start_le, *path], labels={"x": "Year", "y": "Life expectancy (years)"})
    chart.add_scatter(x=history["year"], y=history["life_expectancy"], name="Reported", mode="lines")
    chart.data[0].name, chart.data[0].line.dash = "Model projection", "dash"
    chart.update_layout(height=340, margin=dict(l=5, r=5, t=10, b=5), legend=dict(orientation="h"))
    st.plotly_chart(chart, width="stretch")
    st.warning("The model is evaluated one year ahead only. Longer paths repeat it and keep the other "
               "indicators fixed, so they are illustrative scenarios, not validated forecasts.")


def show_groups():
    year = st.selectbox("Snapshot (3-year average)", sorted(SNAPSHOTS, reverse=True))
    data = groups(year)
    if len(data) < 20:
        st.info("Too few countries have every indicator for this snapshot.")
    else:
        scores = group_scores(data)
        k = st.slider("Number of groups", 2, 8, ml.best_k(scores))
        grouped = ml.cluster(data, k)
        grouped["Group"] = "Group " + grouped["group"].astype(str)
        st.write(f"**{len(grouped)} countries and economies** have every indicator in this snapshot. "
                 f"Group 1 has the lowest average life expectancy.")
        st.scatter_chart(grouped, x="pca1", y="pca2", color="Group")
        st.caption("Axes are statistical summaries of the indicators, not development scores.")
        fig = px.choropleth(grouped.sort_values("group"), locations="iso3", color="Group", hover_name="country")
        fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        with st.expander("Average indicators per group"):
            st.dataframe(grouped.groupby("Group")[CLUSTER_FEATURES].mean().round(2), width="stretch")
        with st.expander("Silhouette score by number of groups"):
            st.bar_chart(scores)
            st.caption("Higher means better separated groups. Groups are descriptive; k-means always finds groups.")
        st.dataframe(grouped[["country", "region", "income_group", "Group"]].sort_values("country"),
                     hide_index=True, width="stretch")


header("Life expectancy", "Forecasts, model results and country groups.")
st.caption("Results describe associations in country-level data. They are not causal effects or official forecasts.")
evaluation_tab, calculator_tab, groups_tab = st.tabs(["Model evaluation", "Forecast calculator", "Country groups"])


try:
    modified_at = (MODEL_DIR / DASHBOARD_FILE).stat().st_mtime_ns
    pipeline, metadata = dashboard_model(modified_at)
except (OSError, RuntimeError):
    pipeline = None

with evaluation_tab:
    if pipeline is None:
        st.info("Run `python -m gdie.train --dashboard-only` to create the forecast model.")
    else:
        show_evaluation(modified_at, metadata)

with calculator_tab:
    if pipeline is None:
        st.info("Run `python -m gdie.train --dashboard-only` to create the forecast model.")
    else:
        show_calculator(pipeline)

with groups_tab:
    show_groups()
