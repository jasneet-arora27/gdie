import streamlit as st

from app_pages.common import header, indicator_keys, label, observations, require_data

header("Relationships", "Two indicators across countries in one year. Correlation is not causation.")
df = observations()
require_data(df)

keys = indicator_keys(df)
if len(keys) < 2:
    st.info("At least two indicators are needed to compare relationships.")
    st.stop()
a, b, c = st.columns(3)
x_key = a.selectbox("X indicator", keys, format_func=label,
                    index=keys.index("gdp_per_capita_usd") if "gdp_per_capita_usd" in keys else 0)
y_keys = [k for k in keys if k != x_key]
y_key = b.selectbox("Y indicator", y_keys, format_func=label,
                    index=y_keys.index("life_expectancy_years") if "life_expectancy_years" in y_keys else 0)

x = df[df["key"] == x_key].rename(columns={"value": "x"})[["iso3", "country", "region", "year", "x"]]
y = df[df["key"] == y_key].rename(columns={"value": "y"})[["iso3", "year", "y"]]
pairs = x.merge(y, on=["iso3", "year"])
years = sorted(pairs["year"].unique())
if not years:
    st.info("These indicators have no year in common.")
    st.stop()
year = c.selectbox("Year", years, index=len(years) - 1)
pairs = pairs[pairs["year"] == year]

cols = st.columns(3)
cols[0].metric("Countries", len(pairs), border=True)
if len(pairs) >= 3:
    cols[1].metric("Pearson", f"{pairs['x'].corr(pairs['y']):.3f}", border=True)
    cols[2].metric("Spearman", f"{pairs['x'].corr(pairs['y'], method='spearman'):.3f}", border=True)
    with st.container(border=True):
        st.subheader(f"{label(x_key)} vs {label(y_key)}, {year}")
        st.scatter_chart(pairs, x="x", y="y", color="region", x_label=label(x_key), y_label=label(y_key))
    with st.expander("Values used"):
        st.dataframe(pairs[["country", "region", "x", "y"]].rename(columns={"x": label(x_key), "y": label(y_key)}),
                     hide_index=True, width="stretch")
else:
    st.warning("At least three countries with both values are needed.")
