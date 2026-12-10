"""Shared result panel used by Customer 360 and the What-if Scorer."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.theme import BAND_COLORS, BAND_ORDER, SEG_COLORS, TEAL, RED, badge, show_chart, show_df
from core.data import SEGMENT_TEXT, BAND_TEXT


def customer_message(res: dict) -> str:
    """The short message the customer sees in the app."""
    ex = res["explanation"]; band = res["band"]; met = ex["benchmarks_met"]
    msg = f"Your financial health is **{band}**. You meet **{met} of 3** healthy benchmarks (savings, debt, spending)."
    if ex["areas"]:
        first = ex["areas"][0]
        msg += f" Your biggest opportunity: {first['message'].rstrip('.')}. {first['recommendation']}"
    else:
        msg += " Keep up your current habits and consider long-term investing."
    return msg


def render_result(res: dict, key: str):
    ex = res["explanation"]
    with st.container(border=True):
        st.caption("Message shown to the customer in the app")
        st.markdown(customer_message(res))

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="syn-card"><h4>Customer segment</h4>{badge(res["segment"], SEG_COLORS[res["segment"]])}'
                    f'<p class="syn-muted" style="margin-top:10px">{SEGMENT_TEXT[res["segment"]]}</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="syn-card"><h4>Financial health</h4>{badge(res["band"], BAND_COLORS[res["band"]])}'
                    f'<p class="syn-muted" style="margin-top:10px">{BAND_TEXT[res["band"]]}<br>Model confidence: <b>{res["confidence"]:.0%}</b> &middot; '
                    f'Benchmarks met: <b>{ex["benchmarks_met"]} of 3</b></p></div>', unsafe_allow_html=True)
    with c3:
        r = res["ratios"]
        st.markdown(f'<div class="syn-card"><h4>Key ratios</h4><p class="syn-muted">'
                    f'Savings: <b>{r["savings_to_income"]:.1f}</b> months of income<br>'
                    f'Debt load: <b>{r["debt_to_income"] * 36:.1f}</b> months of income<br>'
                    f'Spending: <b>{r["spend_ratio"]:.0%}</b> of income</p></div>', unsafe_allow_html=True)

    st.markdown("#### Why this result")
    left, right = st.columns([3, 2])
    with left:
        for w in ex["why"]:
            icon, color = ("OK", TEAL) if w["healthy"] else ("Improve", RED)
            st.markdown(f'<span class="syn-badge" style="background:{color};font-size:0.75rem">{icon}</span>&nbsp; {w["sentence"]}', unsafe_allow_html=True)
        st.caption("Cut-offs are the thresholds the model uses to place a customer in a band. Debt load is shown in months of income "
                   "(the dataset's debt ratio is debt divided by 36 months of income).")
    with right:
        order = [b for b in BAND_ORDER if b in res["proba"]]
        fig = go.Figure(go.Bar(x=[res["proba"][b] for b in order], y=order, orientation="h", marker_color=[BAND_COLORS[b] for b in order],
                               text=[f"{res['proba'][b]:.0%}" for b in order], textposition="outside"))
        fig.update_layout(title="Model probability by band", xaxis=dict(range=[0, 1.15], tickformat=".0%"), yaxis=dict(autorange="reversed"), height=270)
        show_chart(fig, key=f"proba_{key}")

    st.markdown("#### Areas to improve")
    if ex["areas"]:
        for a in ex["areas"]:
            with st.container(border=True):
                st.markdown(f"**{a['message']}**")
                st.markdown(f"Suggested action: {a['recommendation']}")
    else:
        st.success("All three healthy benchmarks are met. No improvement areas identified.")

    with st.expander("Technical details: full decision path of the model"):
        rows = [{"step": i + 1, "measure": p["feature"], "customer value": round(p["customer_value"], 4), "test": f"{p['condition']} {p['threshold']:.4f}",
                 "branch": p["branch_taken"]} for i, p in enumerate(ex["decision_path"])]
        show_df(pd.DataFrame(rows))
        st.caption("Each row is one split of the decision tree that this customer passed through, in order, until the final band was reached.")
