"""Data loading (cached) and descriptive text for segments and bands."""
import json
from pathlib import Path
import pandas as pd
import streamlit as st
from core.theme import SEG_ORDER, BAND_ORDER

ROOT = Path(__file__).resolve().parents[1]
DATA, MODELS = ROOT / "data", ROOT / "models"

SEGMENT_TEXT = {
    "High-Income Savers": "Highest income and savings, low debt burden, oldest group. The safest and most valuable customers.",
    "Active Transaction Customers": "Highest transaction activity with mid income. An engagement-driven segment.",
    "Low-Income Customers": "Lowest income and savings, youngest group, thin financial buffer.",
    "High Debt-Burdened Customers": "Debt load about five times the other segments and the highest spending pressure.",
}
BAND_TEXT = {
    "Excellent": "Strong savings buffer, low debt, spending under control.",
    "Good": "Solid position with one or two areas to strengthen.",
    "Fair": "Noticeable pressure on savings, debt or spending.",
    "Poor": "Weak buffer combined with high debt or spending.",
    "At Risk": "Very thin buffer, heavy debt and spending close to or above income.",
}


@st.cache_data(show_spinner=False)
def load_master() -> pd.DataFrame:
    df = pd.read_parquet(DATA / "customer_master.parquet")
    df["Segment"] = pd.Categorical(df["Segment"], SEG_ORDER, ordered=True)
    df["financial_health_band"] = pd.Categorical(df["financial_health_band"], BAND_ORDER, ordered=True)
    df["debt_months_income"] = df["debt_to_income_ratio"] * 36
    return df


@st.cache_data(show_spinner=False)
def load_validation() -> dict:
    return json.loads((DATA / "validation.json").read_text())


@st.cache_data(show_spinner=False)
def load_recommendations() -> pd.DataFrame:
    return pd.read_csv(MODELS / "segment_recommendations.csv")


@st.cache_data(show_spinner=False)
def load_health_metrics() -> dict:
    return json.loads((MODELS / "financial_health_metrics.json").read_text())


@st.cache_data(show_spinner=False)
def load_health_config() -> dict:
    return json.loads((MODELS / "financial_health_config.json").read_text())
