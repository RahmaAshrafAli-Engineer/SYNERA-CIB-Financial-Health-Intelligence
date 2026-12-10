"""Model loading and scoring: customer segmentation (K-Means pipeline) and financial health (decision tree)."""
import json
import joblib
import pandas as pd
import streamlit as st
from core.data import MODELS
from core.explain import explain_customer

SEG_FEATURES = ["age", "monthly_income", "savings", "debt_to_income_ratio", "Total_Transactions", "expense_to_income_ratio"]


@st.cache_resource(show_spinner=False)
def load_models():
    pipe = joblib.load(MODELS / "segmentation_pipeline.pkl")
    names = {int(k): v for k, v in json.loads((MODELS / "segment_names.json").read_text()).items()}
    art = joblib.load(MODELS / "financial_health_model.joblib")
    return pipe, names, art


def score_features(age, income, savings, dti, transactions, expense_ratio, s2i, spend_ratio) -> dict:
    """Run both models on already-computed features."""
    pipe, names, art = load_models()
    seg_row = pd.DataFrame([{"age": age, "monthly_income": income, "savings": savings, "debt_to_income_ratio": dti,
                             "Total_Transactions": transactions, "expense_to_income_ratio": expense_ratio}])[SEG_FEATURES]
    segment = names[int(pipe.predict(seg_row)[0])]
    X = pd.DataFrame([{"savings_to_income_ratio": s2i, "debt_to_income_ratio": dti, "spend_ratio": spend_ratio}])[art["features"]]
    proba = dict(zip(art["classes"], art["model"].predict_proba(X)[0]))
    band = max(proba, key=proba.get)
    return {"segment": segment, "band": band, "proba": proba, "confidence": proba[band],
            "explanation": explain_customer({"savings_to_income_ratio": s2i, "debt_to_income_ratio": dti, "spend_ratio": spend_ratio}, art),
            "ratios": {"savings_to_income": s2i, "debt_to_income": dti, "spend_ratio": spend_ratio, "expense_ratio": expense_ratio}}


def score_inputs(age, income, expenses, monthly_spend, savings, debt, transactions) -> dict:
    """Score a customer described by raw amounts (what-if scorer)."""
    income = max(float(income), 1.0)
    dti = min(debt / (36.0 * income), 1.2)                   # same definition and cap as the dataset
    return score_features(age, income, savings, dti, transactions, expenses / income, savings / income, monthly_spend / income)
