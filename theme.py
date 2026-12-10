"""Branding, colours and small UI helpers shared by every page."""
import streamlit as st
from core import config

NAVY, TEAL, BLUE, AMBER, RED, ORANGE, GREY = "#0B2545", "#1B998B", "#3D7EAA", "#F2A541", "#D1495B", "#E07A5F", "#64748B"

SEG_ORDER = ["High-Income Savers", "Active Transaction Customers", "Low-Income Customers", "High Debt-Burdened Customers"]
SEG_COLORS = {"High-Income Savers": TEAL, "Active Transaction Customers": BLUE, "Low-Income Customers": AMBER, "High Debt-Burdened Customers": RED}
BAND_ORDER = ["Excellent", "Good", "Fair", "Poor", "At Risk"]
BAND_COLORS = {"Excellent": TEAL, "Good": BLUE, "Fair": AMBER, "Poor": ORANGE, "At Risk": RED}

CSS = f"""
<style>
.block-container {{padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1280px;}}
h1, h2, h3, h4 {{color: {NAVY}; letter-spacing: -0.01em;}}
footer {{visibility: hidden;}}
[data-testid="stSidebar"] {{background: {NAVY};}}
[data-testid="stSidebar"] * {{color: #E6EEF8;}}
[data-testid="stSidebar"] a[aria-current="page"] {{background: #1d4577;}}
.syn-banner {{background: linear-gradient(100deg, {NAVY} 0%, #12396b 100%); color: white; padding: 22px 28px;
              border-radius: 14px; margin-bottom: 18px; border-left: 8px solid {TEAL};}}
.syn-banner h1 {{color: white; margin: 0; font-size: 1.85rem;}}
.syn-banner p {{color: #CADCFC; margin: 6px 0 0 0; font-size: 1.02rem;}}
.syn-badge {{display: inline-block; padding: 3px 12px; border-radius: 999px; color: white !important; font-weight: 600; font-size: 0.85rem;}}
.syn-card {{border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px 18px; background: white; height: 100%; min-height: 168px;}}
.syn-card h4 {{margin: 0 0 6px 0; font-size: 1.0rem;}}
.syn-muted {{color: {GREY}; font-size: 0.9rem;}}
.syn-insight {{border-left: 5px solid {AMBER}; background: #FFF8E8; padding: 12px 18px; border-radius: 8px; margin: 10px 0; color: #1F2937;}}
.syn-insight ul {{margin: 6px 0 0 0; padding-left: 20px;}}
.syn-footer {{text-align: center; color: {GREY}; font-size: 0.82rem; padding: 18px 0 4px 0; border-top: 1px solid #E2E8F0; margin-top: 28px;}}
.syn-sidebrand {{padding: 4px 2px 10px 2px;}}
.syn-sidebrand .t {{font-size: 1.35rem; font-weight: 800; letter-spacing: 0.04em;}}
.syn-sidebrand .s {{font-size: 0.85rem; opacity: .85;}}
.syn-author {{font-size: 0.82rem; line-height: 1.45; border-top: 1px solid #2d4a73; padding-top: 10px; margin-top: 14px;}}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = ""):
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="syn-banner"><h1>{title}</h1>{sub}</div>', unsafe_allow_html=True)


def badge(text: str, color: str) -> str:
    return f'<span class="syn-badge" style="background:{color}">{text}</span>'


def insight(points, title="Insights"):
    items = "".join(f"<li>{p}</li>" for p in points)
    st.markdown(f'<div class="syn-insight"><b>{title}</b><ul>{items}</ul></div>', unsafe_allow_html=True)


def footer():
    st.markdown(
        f'<div class="syn-footer">&copy; {config.YEAR} {config.AUTHOR_NAME} &middot; {config.PROJECT} &middot; '
        f'Synthetic data: names are symbolic and numbers do not describe any real bank.</div>', unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        f'<div class="syn-sidebrand"><div class="t">SYNERA</div><div class="s">Customer Intelligence &middot; {config.BANK_LABEL}</div></div>',
        unsafe_allow_html=True)


def sidebar_author():
    links = []
    if config.LINKEDIN_URL: links.append(f'<a href="{config.LINKEDIN_URL}" style="color:#7fd3c9">LinkedIn</a>')
    if config.GITHUB_URL: links.append(f'<a href="{config.GITHUB_URL}" style="color:#7fd3c9">GitHub</a>')
    link_html = ("<br>" + " &middot; ".join(links)) if links else ""
    st.sidebar.markdown(
        f'<div class="syn-author">Developed by<br><b>{config.AUTHOR_NAME}</b><br>{config.AUTHOR_ROLE}{link_html}<br>'
        f'<span style="opacity:.8">v{config.VERSION} &middot; Synthetic data</span></div>', unsafe_allow_html=True)


def show_chart(fig, **kw):
    fig.update_layout(template="plotly_white", margin=dict(l=10, r=10, t=50, b=10), font=dict(size=13), title_font=dict(size=16, color=NAVY))
    try:
        st.plotly_chart(fig, width="stretch", **kw)
    except TypeError:                       # older Streamlit versions
        st.plotly_chart(fig, use_container_width=True, **kw)


def show_df(df, **kw):
    try:
        st.dataframe(df, hide_index=True, width="stretch", **kw)
    except TypeError:
        st.dataframe(df, hide_index=True, use_container_width=True, **kw)
