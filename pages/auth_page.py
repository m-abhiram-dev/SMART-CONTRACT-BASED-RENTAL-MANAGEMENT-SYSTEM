import streamlit as st

from database.db import connection
from utils.auth import register_user, verify_user


def render_auth():
    st.markdown("<div class='login-wrap'>", unsafe_allow_html=True)
    st.markdown("<div class='brand'>Smart<span>Rent</span></div><div class='muted'>Rental management, made accountable.</div>", unsafe_allow_html=True)
    login_tab, register_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Username or email", placeholder="name@example.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if submitted:
            user = verify_user(email, password)
            if user:
                st.session_state["user"] = user
                st.rerun()
            st.error("Email or password is incorrect.")
        st.caption("Demo: admin@smartrent.demo / Admin123! · landlord@smartrent.demo / Landlord123! · tenant@smartrent.demo / Tenant123!")
    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full name")
            email = st.text_input("Email address", key="register_email")
            password = st.text_input("Password", type="password", key="register_password", help="Use at least 8 characters.")
            role = st.selectbox("Account type", ["landlord", "tenant"])
            wallet = st.text_input("Wallet address (optional)")
            submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if submitted:
            if not name.strip() or "@" not in email or len(password) < 8:
                st.error("Enter a name, valid email, and password with at least 8 characters.")
            else:
                try:
                    register_user(name, email, password, role, wallet)
                    st.success("Account created. Sign in to continue.")
                except Exception as exc:
                    st.error("That email is already registered." if "UNIQUE" in str(exc) else str(exc))
    st.markdown("</div>", unsafe_allow_html=True)
