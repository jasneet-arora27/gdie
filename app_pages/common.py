"""Helpers shared by the dashboard pages."""
import pandas as pd
import streamlit as st

from gdie import data
from gdie.config import INDICATORS, WORLD_BANK_SOURCE, label


@st.cache_data(ttl="10m", show_spinner="Loading data…")
def observations() -> pd.DataFrame:
    return data.load_long()


@st.cache_data(ttl="10m", show_spinner="Loading data…")
def panel() -> pd.DataFrame:
    return data.load_panel()


def header(title: str, subtitle: str) -> None:
    st.title(title)
    st.caption(subtitle)


def require_data(df: pd.DataFrame) -> None:
    if df.empty:
        st.warning("No data available. Run notebook 01 to load the World Bank data.")
        st.stop()


def indicator_keys(df: pd.DataFrame) -> list[str]:
    """Indicators that have data, in the order defined in config."""
    present = set(df["key"])
    return [key for key in INDICATORS if key in present]


def countries(df: pd.DataFrame) -> pd.DataFrame:
    return df[["iso3", "country"]].drop_duplicates().sort_values("country")


def coverage(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["category", "key", "indicator", "code"], as_index=False)
        .agg(countries=("iso3", "nunique"), first_year=("year", "min"),
             latest_year=("year", "max"), values=("value", "size"))
    )


def fmt(value: float) -> str:
    if pd.isna(value):
        return "Not reported"
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:,.2f}"


def source_note() -> None:
    st.caption(f"Source: {WORLD_BANK_SOURCE} (CC BY 4.0). Values can have gaps and may be revised by the source.")


__all__ = ["observations", "panel", "header", "require_data", "indicator_keys", "countries",
           "coverage", "fmt", "source_note", "label"]
