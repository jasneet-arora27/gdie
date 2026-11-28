"""GDIE dashboard. Run with: streamlit run app.py"""
import logging

import psycopg
import streamlit as st

st.set_page_config(page_title="GDIE | Global Development Indicators", page_icon=":material/public:", layout="wide")

page = st.navigation(
    {
        "Explore": [
            st.Page("app_pages/overview.py", title="Overview", icon=":material/dashboard:", default=True),
            st.Page("app_pages/indicators.py", title="Indicators", icon=":material/monitoring:"),
            st.Page("app_pages/country.py", title="Country profile", icon=":material/flag:"),
            st.Page("app_pages/compare.py", title="Compare countries", icon=":material/compare_arrows:"),
        ],
        "Analysis": [
            st.Page("app_pages/relationships.py", title="Relationships", icon=":material/scatter_plot:"),
            st.Page("app_pages/coverage.py", title="Data coverage", icon=":material/fact_check:"),
        ],
        "Machine learning": [
            st.Page("app_pages/life_expectancy.py", title="Life expectancy", icon=":material/science:"),
        ],
    }
)

try:
    page.run()
except (RuntimeError, psycopg.Error):
    logging.exception("Could not load data")
    st.error("Could not load data. Check the database connection and run notebooks 01 and 02.")
