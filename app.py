import streamlit as st

from components.sidebar import render_sidebar
from config import APP_TITLE, ASSETS_DIR
from database.db import initialize_database
from pages.auth_page import render_auth
from pages.dashboard import render_dashboard
from pages.properties import render_properties
from pages.agreements import render_agreements
from pages.smart_contracts import render_smart_contracts
from pages.transactions import render_transactions
from pages.reports import render_reports
from pages.users import render_users

st.set_page_config(page_title=APP_TITLE, page_icon="🏠", layout="wide", initial_sidebar_state="expanded")
css = ASSETS_DIR / "styles.css"
st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
initialize_database()

if "user" not in st.session_state:
    render_auth()
    st.stop()

user = st.session_state["user"]
section = render_sidebar(user)
routes = {
    "Dashboard": render_dashboard,
    "Properties": render_properties,
    "Rental Agreements": render_agreements,
    "Smart Contracts": render_smart_contracts,
    "Transactions": render_transactions,
    "Reports": render_reports,
    "User Management": render_users,
}
if section == "User Management" and user["role"] != "admin":
    st.error("This section is restricted to administrators.")
    st.stop()
routes[section](user)
