import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st
from core.theme import BAND_ORDER, page_header, footer, show_df
from core.data import load_master
from core.models import score_features
from core.ui import render_result

df = load_master()
page_header("Customer 360", "One customer: segment, financial health, the reasons behind the result and what to improve")

st.session_state.setdefault("cid_input", df["customer_id"].iloc[0])
def _random(): st.session_state["cid_input"] = df["customer_id"].sample(1).iloc[0]
def _from_band(): st.session_state["cid_input"] = df[df["financial_health_band"] == st.session_state["band_pick"]]["customer_id"].sample(1).iloc[0]

c1, c2, c3 = st.columns([3, 1.3, 2.2])
c1.text_input("Customer ID", key="cid_input", help="Example format: SYN-B1-C0000001")
with c2:
    st.write(""); st.button("Random customer", on_click=_random)
with c3:
    st.selectbox("Or pick an example from a band", BAND_ORDER, key="band_pick", on_change=_from_band, index=None, placeholder="Choose a band")

cid = st.session_state["cid_input"].strip()
row = df[df["customer_id"] == cid]
if row.empty:
    st.error(f"Customer '{cid}' was not found. Check the ID or use the random button."); footer(); st.stop()
r = row.iloc[0]

res = score_features(r["age"], r["monthly_income"], r["savings"], r["debt_to_income_ratio"], r["Total_Transactions"], r["expense_to_income_ratio"], r["savings_to_income_ratio"], r["spend_ratio"])
st.markdown(f"**{cid}** &middot; {r['employment_status']} &middot; age {int(r['age'])}")
render_result(res, key="c360")
if res["band"] != r["financial_health_band"] or res["segment"] != r["Segment"]:
    st.warning(f"The live model gives {res['segment']} / {res['band']}, while the stored labels are {r['Segment']} / {r['financial_health_band']}.")

st.markdown("#### How this customer compares with the segment")
seg_mean = df[df["Segment"] == r["Segment"]]
rows = []
for label, col, fmt in [("Age", "age", "{:.0f}"), ("Monthly income", "monthly_income", "{:,.0f}"), ("Savings", "savings", "{:,.0f}"), ("Existing debt", "existing_debt", "{:,.0f}"),
                        ("Debt load (months of income)", "debt_months_income", "{:.1f}"), ("Expense ratio", "expense_to_income_ratio", "{:.2f}"), ("Transactions (6 months)", "Total_Transactions", "{:.0f}")]:
    v, m = float(r[col]), float(seg_mean[col].mean())
    rows.append({"Measure": label, "Customer": fmt.format(v), f"Average of {r['Segment']}": fmt.format(m), "Difference": f"{(v / m - 1):+.0%}" if m else "n/a"})
show_df(pd.DataFrame(rows))
footer()
