import streamlit as st

from app_pages.common import coverage, header, label, observations, require_data
from gdie import data

header("Data coverage", "See which countries and years have reported data.")
df = observations()
require_data(df)

cols = st.columns(3)
cols[0].metric("Countries and economies", df["iso3"].nunique(), border=True)
cols[1].metric("Values", f"{len(df):,}", border=True)
updated = data.last_update()
cols[2].metric("Last download", f"{updated:%d %b %Y}" if updated else "–", border=True)

table = coverage(df)
total = df["iso3"].nunique()
table["countries_pct"] = (100 * table["countries"] / total).round(0)
with st.container(border=True):
    st.subheader("Coverage by indicator")
    st.dataframe(
        table.rename(columns={"category": "Category", "indicator": "Indicator", "code": "World Bank code",
                              "countries": "Countries", "countries_pct": "% of countries",
                              "first_year": "First year", "latest_year": "Latest year", "values": "Values"})
        .drop(columns="key"),
        hide_index=True, width="stretch")

with st.container(border=True):
    st.subheader("Countries reporting over time")
    key = st.selectbox("Indicator", table["key"].tolist(), format_func=label)
    per_year = df[df["key"] == key].groupby("year")["iso3"].nunique().rename("Countries with a value")
    st.line_chart(per_year)
