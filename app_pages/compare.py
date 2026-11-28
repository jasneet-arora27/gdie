import streamlit as st

from app_pages.common import countries, fmt, header, indicator_keys, label, observations, require_data, source_note

header("Compare countries", "Compare an indicator across countries.")
df = observations()
require_data(df)

key = st.selectbox("Indicator", indicator_keys(df), format_func=label)
rows = df[df["key"] == key]
years = sorted(rows["year"].unique())
year = st.select_slider("Year", years, value=years[-1])
year_rows = rows[rows["year"] == year]

names = countries(df)
selected = st.multiselect("Countries", names["iso3"].tolist(), default=names["iso3"].tolist()[:4],
                          format_func=dict(zip(names["iso3"], names["country"])).get, key="compare_countries")
chosen = year_rows[year_rows["iso3"].isin(selected)].sort_values("value", ascending=False)
missing = set(selected) - set(chosen["iso3"])
if missing:
    labels = dict(zip(names["iso3"], names["country"]))
    st.caption("No value for the selected year: " + ", ".join(sorted(labels[code] for code in missing)) + ".")

with st.container(border=True):
    st.subheader(f"{label(key)}, {year}")
    if chosen.empty:
        st.info("Select at least one country with a reported value in this year.")
    else:
        st.bar_chart(chosen, x="country", y="value", color="country", y_label=label(key))
        table = chosen.assign(Value=chosen["value"].map(fmt))[["country", "region", "income_group", "Value"]]
        st.dataframe(table, hide_index=True, width="stretch")
source_note()
