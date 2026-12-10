"""SYNERA Customer Intelligence: one Streamlit app for the customer segmentation and financial health models (Bank 1 profile).

Developed by Rahma Ashraf Ali Faragallah.  Run:  streamlit run app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
from core import config
from core.theme import inject_css, sidebar_brand, sidebar_author

st.set_page_config(page_title=config.APP_TITLE, page_icon=":material/analytics:", layout="wide", initial_sidebar_state="expanded")
inject_css()

pages = {
    "Dashboard": [
        st.Page("views/overview.py", title="Portfolio Overview", icon=":material/dashboard:", default=True),
        st.Page("views/segments.py", title="Customer Segments", icon=":material/groups:"),
        st.Page("views/financial_health.py", title="Financial Health", icon=":material/monitor_heart:"),
    ],
    "Customer": [
        st.Page("views/customer_360.py", title="Customer 360", icon=":material/person_search:"),
        st.Page("views/scorer.py", title="What-if Scorer", icon=":material/tune:"),
    ],
    "About": [
        st.Page("views/models_validation.py", title="Models and Validation", icon=":material/fact_check:"),
        st.Page("views/about.py", title="About", icon=":material/info:"),
    ],
}
nav = st.navigation(pages, position="hidden")      # custom sidebar: brand on top, navigation, author credit at the bottom
sidebar_brand()
for group, items in pages.items():
    st.sidebar.caption(group.upper())
    for page in items:
        st.sidebar.page_link(page)
sidebar_author()
nav.run()
