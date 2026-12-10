import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import plotly.express as px
import streamlit as st
from core import config
from core.theme import (SEG_ORDER, SEG_COLORS, BAND_ORDER, BAND_COLORS, TEAL, page_header, insight, footer, show_chart)
from core.data import load_master, load_validation

df = load_master(); val = load_validation()
page_header("Portfolio Overview", f"Customer segments and financial health for {config.BANK_LABEL}")

with st.expander("Filters", expanded=False):
    c1, c2 = st.columns(2)
    emp_all = sorted(df["employment_status"].unique())
    emp = c1.multiselect("Employment status", emp_all, default=emp_all)
    age = c2.slider("Age", int(df["age"].min()), int(df["age"].max()), (int(df["age"].min()), int(df["age"].max())))
f = df[df["employment_status"].isin(emp) & df["age"].between(*age)]
if f.empty:
    st.warning("No customers match these filters."); footer(); st.stop()

healthy = f["financial_health_band"].isin(["Excellent", "Good"]).mean()
watch = f["financial_health_band"].isin(["Poor", "At Risk"]).sum()
debt_share = (f["Segment"] == "High Debt-Burdened Customers").mean()
k = st.columns(5)
for col, (label, value, help_) in zip(k, [
        ("Customers", f"{len(f):,}", f"{len(f) / len(df):.0%} of the portfolio"),
        ("Healthy customers", f"{healthy:.1%}", "Excellent + Good: the two best bands"),
        ("Watchlist", f"{watch:,}", "Poor + At Risk: customers needing attention (very small groups)"),
        ("High-debt segment", f"{debt_share:.1%}", "Share of customers in the High Debt-Burdened segment"),
        ("Loan default rate", f"{val['overall_default_rate']:.1%}", "All customers, validation data (not filtered)")]):
    with col, st.container(border=True):
        st.metric(label, value, help=help_)

c1, c2 = st.columns(2)
with c1:
    seg = f["Segment"].value_counts().reindex(SEG_ORDER).rename_axis("Segment").reset_index(name="Customers")
    fig = px.pie(seg, names="Segment", values="Customers", hole=0.55, color="Segment", color_discrete_map=SEG_COLORS, category_orders={"Segment": SEG_ORDER}, title="Customers by segment")
    fig.update_traces(textinfo="percent", sort=False); fig.update_layout(legend=dict(orientation="h", y=-0.12))
    show_chart(fig)
with c2:
    logy = st.toggle("Log scale (bands are very uneven)", value=True)
    bands = f["financial_health_band"].value_counts().reindex(BAND_ORDER).rename_axis("Band").reset_index(name="Customers")
    bands["Share"] = bands["Customers"] / bands["Customers"].sum()
    fig = px.bar(bands, x="Band", y="Customers", color="Band", color_discrete_map=BAND_COLORS, text=bands["Share"].map("{:.1%}".format), title="Customers by financial health band")
    fig.update_layout(showlegend=False, yaxis_type="log" if logy else "linear"); fig.update_traces(textposition="outside")
    show_chart(fig)

ct = (pd.crosstab(f["Segment"], f["financial_health_band"], normalize="index") * 100).reindex(index=SEG_ORDER, columns=BAND_ORDER)
fig = px.imshow(ct, text_auto=".1f", aspect="auto", color_continuous_scale=["#FFFFFF", TEAL], labels=dict(x="Financial health band", y="Segment", color="% of segment"),
                title="Financial health mix inside each segment (% of the segment's customers)")
show_chart(fig)

excellent = (pd.crosstab(f["Segment"], f["financial_health_band"], normalize="index")["Excellent"] * 100).reindex(SEG_ORDER)
wl = f[f["financial_health_band"].isin(["Poor", "At Risk"])]["Segment"].value_counts()
pts = [f"<b>{f['Segment'].value_counts().idxmax()}</b> is the largest segment ({f['Segment'].value_counts(normalize=True).max():.1%} of customers).",
       f"<b>{excellent.idxmax()}</b> has the highest share of Excellent customers ({excellent.max():.1f}%), <b>{excellent.idxmin()}</b> the lowest ({excellent.min():.1f}%)."]
if len(wl): pts.append(f"{wl.iloc[0] / wl.sum():.0%} of the Poor and At Risk watchlist ({int(wl.sum())} customers) belongs to <b>{wl.index[0]}</b>.")
pts.append("Segments describe <i>who customers are</i> (income, savings, debt, activity); bands describe <i>how healthy their finances are</i>. They overlap but are not the same view.")
insight(pts)

with st.expander("Export current view"):
    out = f[["customer_id", "Segment", "financial_health_band", "age", "employment_status", "monthly_income", "savings", "existing_debt"]]
    st.download_button("Download customers (CSV)", out.to_csv(index=False).encode(), "synera_customers_view.csv", "text/csv")
footer()
