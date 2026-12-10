import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from core.theme import BAND_ORDER, BAND_COLORS, page_header, insight, footer, show_chart, show_df
from core.data import load_master, load_validation, load_health_config, BAND_TEXT

df = load_master(); val = load_validation(); cfg = load_health_config(); bench = cfg["benchmarks"]
page_header("Financial Health", "Five ordered bands: Excellent, Good, Fair, Poor, At Risk")
t1, t2, t3, t4 = st.tabs(["Distribution", "What drives the band", "Risk validation", "Behaviour"])

with t1:
    logy = st.toggle("Log scale", value=True, key="fh_log")
    b = df["financial_health_band"].value_counts().reindex(BAND_ORDER).rename_axis("Band").reset_index(name="Customers")
    b["Share"] = b["Customers"] / len(df)
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = px.bar(b, x="Band", y="Customers", color="Band", color_discrete_map=BAND_COLORS, text=b["Share"].map("{:.2%}".format), title="Customers by band")
        fig.update_layout(showlegend=False, yaxis_type="log" if logy else "linear"); fig.update_traces(textposition="outside"); show_chart(fig)
    with c2:
        t = b.copy(); t["Share"] = t["Share"].map("{:.2%}".format); t["Meaning"] = [BAND_TEXT[x] for x in t["Band"]]
        show_df(t)
    insight([f"<b>{b['Share'].iloc[0]:.1%}</b> of customers are Excellent and <b>{b['Share'].iloc[1]:.1%}</b> Good. Poor and At Risk together are only {int(b['Customers'].iloc[3:].sum())} customers, "
             "so any statement about these two bands is statistically fragile: use them as a watchlist, not for precise rates."])

with t2:
    st.markdown("The band is determined by three ratios, compared against healthy benchmarks:")
    st.markdown(f"- **Savings**: at least {bench['savings_to_income_ratio']:.0f} months of income\n"
                f"- **Debt load**: at most {bench['debt_to_income_ratio'] * 36:.1f} months of income (DTI {bench['debt_to_income_ratio']:.2f})\n"
                f"- **Spending**: at most {bench['spend_ratio']:.0%} of income")
    c1, c2, c3 = st.columns(3)
    for c, col, ttl, clip in [(c1, "savings_to_income_ratio", "Savings (months of income)", 30), (c2, "debt_months_income", "Debt load (months of income)", 45), (c3, "spend_ratio", "Spending (share of income)", 1.2)]:
        with c:
            d = df[["financial_health_band", col]].copy(); d[col] = d[col].clip(upper=clip)
            fig = px.box(d, x="financial_health_band", y=col, color="financial_health_band", color_discrete_map=BAND_COLORS, category_orders={"financial_health_band": BAND_ORDER}, points=False, title=ttl)
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None); show_chart(fig)
    fails = df.assign(Savings=df["savings_to_income_ratio"] < bench["savings_to_income_ratio"], Debt=df["debt_to_income_ratio"] > bench["debt_to_income_ratio"],
                      Spending=df["spend_ratio"] > bench["spend_ratio"]).groupby("financial_health_band", observed=True)[["Savings", "Debt", "Spending"]].mean().reindex(BAND_ORDER) * 100
    fig = px.bar(fails.reset_index().melt(id_vars="financial_health_band", var_name="Benchmark missed", value_name="% of customers"), x="financial_health_band", y="% of customers",
                 color="Benchmark missed", barmode="group", color_discrete_map={"Savings": "#1B998B", "Debt": "#D1495B", "Spending": "#F2A541"}, title="Share of customers missing each benchmark, by band")
    fig.update_layout(xaxis_title=None); show_chart(fig)
    insight([f"Among Excellent customers, {fails.loc['Excellent', 'Savings']:.0f}% miss the savings benchmark, {fails.loc['Excellent', 'Debt']:.0f}% the debt benchmark and {fails.loc['Excellent', 'Spending']:.0f}% the spending benchmark; "
             f"among At Risk customers the shares are {fails.loc['At Risk', 'Savings']:.0f}%, {fails.loc['At Risk', 'Debt']:.0f}% and {fails.loc['At Risk', 'Spending']:.0f}%.",
             "A customer can be Excellent and still have an area to improve."])

with t3:
    s = val["band"]
    d = pd.DataFrame({"Band": BAND_ORDER, "rate": [s[x]["default_rate"] for x in BAND_ORDER], "lo": [s[x]["ci_low"] for x in BAND_ORDER], "hi": [s[x]["ci_high"] for x in BAND_ORDER],
                      "n": [s[x]["n"] for x in BAND_ORDER], "late": [s[x]["avg_previous_late_payments"] for x in BAND_ORDER]})
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = go.Figure(go.Bar(x=d["Band"], y=d["rate"], marker_color=[BAND_COLORS[x] for x in d["Band"]],
                               error_y=dict(type="data", symmetric=False, array=d["hi"] - d["rate"], arrayminus=d["rate"] - d["lo"]),
                               text=[f"{r:.1%}<br>n={n:,}" for r, n in zip(d["rate"], d["n"])], textposition="outside"))
        fig.add_hline(y=val["overall_default_rate"], line_dash="dash", line_color="#0B2545", annotation_text=f"overall {val['overall_default_rate']:.1%}")
        fig.update_layout(title="Loan default rate by band (95% interval)", yaxis_tickformat=".0%", yaxis_range=[0, d["hi"].max() * 1.3]); show_chart(fig)
    with c2:
        fig = px.bar(d, x="Band", y="late", color="Band", color_discrete_map=BAND_COLORS, title="Average previous late payments")
        fig.update_layout(showlegend=False, xaxis_title=None); show_chart(fig)
    insight([f"Default rises with every step down the scale: <b>{d['rate'].iloc[0]:.1%}</b> (Excellent) to <b>{d['rate'].iloc[2]:.1%}</b> (Fair) and {d['rate'].iloc[4]:.0%} (At Risk, n = {int(d['n'].iloc[4])}).",
             "Default was never used to define the bands, so this is independent evidence that the bands capture real risk. The intervals for Poor and At Risk are wide.",
             "Evidence from synthetic data."])

with t4:
    beh = df.groupby("financial_health_band", observed=True)[["balance_cv", "min_balance_months", "low_balance_share"]].mean().reindex(BAND_ORDER).reset_index()
    c1, c2, c3 = st.columns(3)
    for c, col, ttl in [(c1, "balance_cv", "Balance volatility"), (c2, "min_balance_months", "Lowest balance (months of expenses)"), (c3, "low_balance_share", "Time below one month of expenses")]:
        with c:
            fig = px.bar(beh, x="financial_health_band", y=col, color="financial_health_band", color_discrete_map=BAND_COLORS, title=ttl)
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None); show_chart(fig)
    insight(["The weaker the band, the more volatile the balance and the closer it gets to zero: what separates customers is the <i>level and stability of their cushion</i>.",
             "Behavioural features were found to add predictive value for default beyond the band alone (see Models and Validation)."])
footer()
