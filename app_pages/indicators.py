import streamlit as st

from gdie.config import CATEGORY_TITLES, INDICATORS
from app_pages.common import countries, header, indicator_keys, label, observations, require_data, source_note

header("Indicators", "Trends and latest reported values for one indicator.")
df = observations()
require_data(df)

available = indicator_keys(df)
categories = {INDICATORS[k][0] for k in available}
category = st.selectbox("Category", [title for title in CATEGORY_TITLES if title in categories])
keys = [k for k in available if INDICATORS[k][0] == category]
key = st.selectbox("Indicator", keys, format_func=label)
rows = df[df["key"] == key]

names = countries(df)
selected = st.multiselect("Countries", names["iso3"].tolist(), default=names["iso3"].tolist()[:4],
                          format_func=dict(zip(names["iso3"], names["country"])).get, key="indicator_countries")
years = sorted(rows["year"].unique())
first, last = st.select_slider("Years", years, value=(years[0], years[-1]))

trend = rows[rows["iso3"].isin(selected) & rows["year"].between(first, last)]
missing = set(selected) - set(trend["iso3"])
if missing:
    labels = dict(zip(names["iso3"], names["country"]))
    st.caption("No values in the selected years: " + ", ".join(sorted(labels[code] for code in missing)) + ".")
with st.container(border=True):
    st.subheader(label(key))
    if trend.empty:
        st.info("Choose at least one country with reported values in this period.")
    else:
        st.line_chart(trend, x="year", y="value", color="country", y_label=label(key))

latest = rows[rows["year"] == rows["year"].max()].sort_values("value", ascending=False)
with st.container(border=True):
    st.subheader(f"All countries, {rows['year'].max()}")
    st.dataframe(latest[["country", "iso3", "region", "value"]], hide_index=True, width="stretch",
                 column_config={"value": st.column_config.NumberColumn(label(key), format="%,.2f")})
source_note()
