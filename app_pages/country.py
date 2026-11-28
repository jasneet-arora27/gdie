import streamlit as st

from app_pages.common import countries, fmt, header, indicator_keys, label, observations, require_data, source_note

header("Country profile", "Reported values and trends for one country or economy.")
df = observations()
require_data(df)

names = countries(df)
lookup = dict(zip(names["iso3"], names["country"]))
options = names["iso3"].tolist()
iso3 = st.selectbox("Country", options, index=options.index("IND") if "IND" in options else 0, format_func=lookup.get)
rows = df[df["iso3"] == iso3]
meta = rows.iloc[0]

st.subheader(lookup[iso3])
st.caption(f"{iso3} · {meta['region']} · {meta['income_group']} (current World Bank classification)")
cols = st.columns(3)
cols[0].metric("Values", f"{len(rows):,}", border=True)
cols[1].metric("Indicators", rows["key"].nunique(), border=True)
cols[2].metric("Latest year", int(rows["year"].max()), border=True)

key = st.selectbox("Indicator", indicator_keys(rows), format_func=label)
with st.container(border=True):
    st.subheader(label(key))
    st.line_chart(rows[rows["key"] == key].sort_values("year"), x="year", y="value", y_label=label(key))

with st.container(border=True):
    st.subheader("Latest value of each indicator")
    latest = rows.sort_values("year").groupby("key", as_index=False).tail(1)
    latest = latest.assign(Value=latest["value"].map(fmt)).sort_values(["category", "indicator"])
    st.dataframe(latest[["category", "indicator", "Value", "year"]], hide_index=True, width="stretch")
source_note()
