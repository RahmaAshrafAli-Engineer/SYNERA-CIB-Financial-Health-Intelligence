import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st
from core.theme import SEG_ORDER, page_header, footer, show_df
from core.data import load_master
from core.models import score_inputs
from core.ui import render_result

df = load_master()
page_header("What-if Scorer", "Enter a customer's figures to get the segment, the financial health band and the explanation")

COLS = ["age", "monthly_income", "monthly_expenses", "savings", "existing_debt", "Total_Transactions"]
med = df[COLS].median(); med["spend"] = (df["spend_ratio"] * df["monthly_income"]).median()
PRESETS = {"Median customer": med}
for s in SEG_ORDER:
    d = df[df["Segment"] == s]
    m = d[COLS].median(); m["spend"] = (d["spend_ratio"] * d["monthly_income"]).median()
    PRESETS[f"Typical: {s}"] = m
KEYS = {"sc_age": "age", "sc_income": "monthly_income", "sc_expenses": "monthly_expenses", "sc_spend": "spend", "sc_savings": "savings", "sc_debt": "existing_debt", "sc_txn": "Total_Transactions"}

def _apply():
    p = PRESETS[st.session_state["sc_preset"]]
    for k, col in KEYS.items(): st.session_state[k] = float(round(p[col], 0))
for k, col in KEYS.items(): st.session_state.setdefault(k, float(round(med[col], 0)))

st.selectbox("Start from a typical customer", list(PRESETS), key="sc_preset", on_change=_apply)
a, b, c = st.columns(3)
age = a.number_input("Age", 18.0, 100.0, step=1.0, key="sc_age", format="%.0f")
income = a.number_input("Monthly income", 1.0, 1_000_000.0, step=100.0, key="sc_income", format="%.0f")
txn = a.number_input("Transactions in six months", 0.0, 1000.0, step=1.0, key="sc_txn", format="%.0f")
expenses = b.number_input("Monthly expenses", 0.0, 1_000_000.0, step=100.0, key="sc_expenses", format="%.0f")
spend = b.number_input("Average monthly spending (transactions)", 0.0, 1_000_000.0, step=100.0, key="sc_spend", format="%.0f", help="Used for the spending ratio of the health model")
savings = c.number_input("Savings", 0.0, 100_000_000.0, step=1000.0, key="sc_savings", format="%.0f")
debt = c.number_input("Existing debt", 0.0, 100_000_000.0, step=1000.0, key="sc_debt", format="%.0f")

res = score_inputs(age, income, expenses, spend, savings, debt, txn)
st.divider()
render_result(res, key="scorer")

with st.expander("Try a scenario: what changes if the customer improves?"):
    s1, s2, s3 = st.columns(3)
    more_sav = s1.slider("Extra savings (months of income)", 0.0, 12.0, 0.0, 0.5)
    less_debt = s2.slider("Debt reduction (%)", 0, 100, 0, 5)
    less_spend = s3.slider("Spending reduction (%)", 0, 40, 0, 5, help="Applied to both expenses and average spending")
    new = score_inputs(age, income, expenses * (1 - less_spend / 100), spend * (1 - less_spend / 100), savings + more_sav * income, debt * (1 - less_debt / 100), txn)
    show_df(pd.DataFrame({"": ["Segment", "Financial health band", "Benchmarks met", "Savings (months of income)", "Debt load (months of income)", "Spending (% of income)"],
                          "Current": [res["segment"], res["band"], f"{res['explanation']['benchmarks_met']} of 3", f"{res['ratios']['savings_to_income']:.1f}", f"{res['ratios']['debt_to_income'] * 36:.1f}", f"{res['ratios']['spend_ratio']:.0%}"],
                          "Scenario": [new["segment"], new["band"], f"{new['explanation']['benchmarks_met']} of 3", f"{new['ratios']['savings_to_income']:.1f}", f"{new['ratios']['debt_to_income'] * 36:.1f}", f"{new['ratios']['spend_ratio']:.0%}"]}))
    if (new["band"], new["segment"]) != (res["band"], res["segment"]): st.success(f"The scenario moves the customer to {new['band']} / {new['segment']}.")
    else: st.caption("The scenario does not change the band or the segment.")
st.caption("Debt ratio uses the dataset definition (debt divided by 36 months of income, capped at 1.2). Results come from the same two models used in the dashboard.")
footer()
