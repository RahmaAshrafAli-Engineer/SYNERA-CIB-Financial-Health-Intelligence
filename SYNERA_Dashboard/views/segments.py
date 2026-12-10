import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from core.theme import SEG_ORDER, SEG_COLORS, badge, page_header, insight, footer, show_chart, show_df
from core.data import load_master, load_validation, load_recommendations, SEGMENT_TEXT

df = load_master(); val = load_validation()
page_header("Customer Segments", "Four behavioural segments built with K-Means on income, savings, debt, activity and spending pressure")

cols = st.columns(4)
for c, s in zip(cols, SEG_ORDER):
    n = int((df["Segment"] == s).sum())
    with c:
        st.markdown(f'<div class="syn-card">{badge(s, SEG_COLORS[s])}<h4 style="margin-top:10px">{n / len(df):.1%} of customers</h4>'
                    f'<p class="syn-muted">{SEGMENT_TEXT[s]}</p></div>', unsafe_allow_html=True)
st.write("")
t1, t2, t3, t4 = st.tabs(["Profiles", "Spending and behaviour", "Risk validation", "Recommended actions"])
FEATS = {"age": "Age", "monthly_income": "Monthly income", "savings": "Savings", "debt_months_income": "Debt (months of income)",
         "Total_Transactions": "Transactions (6 months)", "expense_to_income_ratio": "Expense ratio"}

with t1:
    prof = df.groupby("Segment", observed=True).agg(Customers=("customer_id", "size"), **{v: (k, "mean") for k, v in FEATS.items()}).reindex(SEG_ORDER)
    show_df(prof.round(2).reset_index())
    z = (df.groupby("Segment", observed=True)[list(FEATS)].mean() - df[list(FEATS)].mean()) / df[list(FEATS)].std()
    z = z.reindex(SEG_ORDER); z.columns = list(FEATS.values())
    fig = px.imshow(z, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1.5, zmax=1.5, title="Segment fingerprint (standard deviations from the average customer)")
    show_chart(fig)
    insight(["Red cells are above the average customer, blue cells below. Each segment has a clear signature: savers lead on income and savings, "
             "the high-debt segment on debt and expense ratio, the active segment on transactions, and the low-income segment trails on income and savings."])

with t2:
    ct = (pd.crosstab(df["Segment"], df["top_spending_category"], normalize="index") * 100).reindex(SEG_ORDER)
    fig = px.imshow(ct, text_auto=".0f", aspect="auto", color_continuous_scale=["#FFFFFF", "#3D7EAA"], title="Top spending category by segment (% of the segment)")
    show_chart(fig)
    beh = df.groupby("Segment", observed=True)[["balance_cv", "min_balance_months", "low_balance_share"]].mean().reindex(SEG_ORDER).reset_index()
    c1, c2, c3 = st.columns(3)
    for c, col, ttl in [(c1, "balance_cv", "Balance volatility"), (c2, "min_balance_months", "Lowest balance (months of expenses)"), (c3, "low_balance_share", "Time below one month of expenses")]:
        with c:
            fig = px.bar(beh, x="Segment", y=col, color="Segment", color_discrete_map=SEG_COLORS, title=ttl)
            fig.update_layout(showlegend=False, xaxis_title=None, xaxis_showticklabels=False, yaxis_title=None); show_chart(fig)
    st.caption("Behaviour is computed from the six months of transactions before the loans started.")

with t3:
    s = val["segment"]
    d = pd.DataFrame({"Segment": SEG_ORDER, "rate": [s[x]["default_rate"] for x in SEG_ORDER], "lo": [s[x]["ci_low"] for x in SEG_ORDER],
                      "hi": [s[x]["ci_high"] for x in SEG_ORDER], "n": [s[x]["n"] for x in SEG_ORDER], "late": [s[x]["avg_previous_late_payments"] for x in SEG_ORDER]})
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = go.Figure(go.Bar(x=d["Segment"], y=d["rate"], marker_color=[SEG_COLORS[x] for x in d["Segment"]],
                               error_y=dict(type="data", symmetric=False, array=d["hi"] - d["rate"], arrayminus=d["rate"] - d["lo"]),
                               text=[f"{r:.1%}" for r in d["rate"]], textposition="outside"))
        fig.add_hline(y=val["overall_default_rate"], line_dash="dash", line_color="#D1495B", annotation_text=f"overall {val['overall_default_rate']:.1%}")
        fig.update_layout(title="Loan default rate by segment (95% interval)", yaxis_tickformat=".0%", yaxis_range=[0, d["hi"].max() * 1.25]); show_chart(fig)
    with c2:
        fig = px.bar(d, x="Segment", y="late", color="Segment", color_discrete_map=SEG_COLORS, title="Average previous late payments")
        fig.update_layout(showlegend=False, xaxis_showticklabels=False, xaxis_title=None); show_chart(fig)
    insight([f"Default rises from <b>{d['rate'].min():.1%}</b> ({d.loc[d['rate'].idxmin(), 'Segment']}) to <b>{d['rate'].max():.1%}</b> ({d.loc[d['rate'].idxmax(), 'Segment']}), "
             f"about {d['rate'].max() / d['rate'].min():.1f}x, although default was never used to build the segments.",
             "Past late payments follow the same order, which supports the risk reading of the segments.",
             "Evidence from synthetic data: it shows the segmentation captures risk structure, not real-world default drivers."])

with t4:
    rec = load_recommendations().set_index("Segment")
    for sname in SEG_ORDER:
        if sname in rec.index:
            with st.container(border=True):
                st.markdown(f"{badge(sname, SEG_COLORS[sname])} &nbsp; **{rec.loc[sname, 'Risk profile']}**", unsafe_allow_html=True)
                st.markdown(rec.loc[sname, "Suggested actions"])
footer()
