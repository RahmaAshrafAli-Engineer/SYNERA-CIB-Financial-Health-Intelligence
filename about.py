import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from core import config
from core.theme import page_header, footer, TEAL

page_header("About", f"{config.PROJECT}")
st.markdown(f'<div class="syn-card" style="border-left:8px solid {TEAL}"><h3 style="margin:0">{config.AUTHOR_NAME}</h3>'
            f'<p class="syn-muted" style="font-size:1.05rem;margin:4px 0 0 0">{config.AUTHOR_ROLE}</p></div>', unsafe_allow_html=True)
st.write("")
st.markdown(f"SYNERA is a team project in AI and FinTech: banks learn from shared patterns without exchanging raw customer data (Federated Learning). "
            f"The two models shown here, **customer segmentation** and **financial health classification**, their analysis and this dashboard were developed by **{config.AUTHOR_NAME}** "
            f"for the {config.BANK_LABEL} data profile.")
c1, c2 = st.columns(2)
with c1, st.container(border=True):
    st.markdown("**In this dashboard**")
    st.markdown("- Portfolio overview and filters\n- Segment profiles, spending and behaviour, risk validation, recommended actions\n- Financial health bands, drivers and validation\n"
                "- Customer 360 with a customer-facing explanation\n- What-if scorer with scenarios\n- Model cards and evaluation protocol")
with c2, st.container(border=True):
    st.markdown("**Important notes**")
    st.markdown("- All data is **synthetic**; the bank name is a symbolic label of a generated profile.\n- Not an official product of any bank and not financial advice.\n"
                "- Results describe the simulated data only.")
if config.LINKEDIN_URL or config.GITHUB_URL:
    st.markdown("**Contact**  \n" + " &middot; ".join(x for x in [f"[LinkedIn]({config.LINKEDIN_URL})" if config.LINKEDIN_URL else "", f"[GitHub]({config.GITHUB_URL})" if config.GITHUB_URL else ""] if x), unsafe_allow_html=True)
st.caption(f"Version {config.VERSION} | {config.YEAR}")
footer()
