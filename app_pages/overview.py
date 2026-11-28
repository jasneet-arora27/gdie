import streamlit as st

from app_pages.common import coverage, countries, indicator_keys, label, observations, require_data, source_note

st.title("Global Development Indicators Explorer")
st.write("World Bank data on the economy, health, education, technology and population.")

df = observations()
require_data(df)

cols = st.columns(4)
cols[0].metric("Countries and economies", f"{df['iso3'].nunique():,}", border=True)
cols[1].metric("Values", f"{len(df):,}", border=True)
cols[2].metric("Indicators", df["key"].nunique(), border=True)
cols[3].metric("Years", f"{df['year'].min()}–{df['year'].max()}", border=True)

with st.container(border=True):
    st.subheader("Trend")
    names = countries(df)
    options = names["iso3"].tolist()
    left, right = st.columns(2)
    iso3 = left.selectbox("Country", options, index=options.index("IND") if "IND" in options else 0,
                          format_func=dict(zip(names["iso3"], names["country"])).get)
    keys = indicator_keys(df)
    key = right.selectbox("Indicator", keys, index=keys.index("life_expectancy_years") if "life_expectancy_years" in keys else 0,
                          format_func=label)
    trend = df[(df["iso3"] == iso3) & (df["key"] == key)].sort_values("year")
    if trend.empty:
        st.info("No reported values for this country and indicator.")
    else:
        st.line_chart(trend, x="year", y="value", y_label=label(key))
        st.caption("Missing years are not estimated; the line joins the years that were reported.")

with st.container(border=True):
    st.subheader("Data availability")
    table = coverage(df).rename(columns={"category": "Category", "indicator": "Indicator", "code": "World Bank code",
                                         "countries": "Countries", "first_year": "First year",
                                         "latest_year": "Latest year", "values": "Values"})
    st.dataframe(table.drop(columns="key"), hide_index=True, width="stretch")

source_note()
