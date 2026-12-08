import bcrypt
import streamlit as st

from database.db import connection


def verify_user(email, password):
    with connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE lower(email)=lower(?) AND is_active=1", (email.strip(),)).fetchone()
    if user and bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return dict(user)
    return None


def register_user(name, email, password, role, wallet=""):
    if role not in {"landlord", "tenant"}:
        raise ValueError("Self-registration is available for landlords and tenants only.")
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    with connection() as conn:
        conn.execute("INSERT INTO users(name,email,password_hash,role,wallet_address) VALUES(?,?,?,?,?)",
                     (name.strip(), email.strip().lower(), password_hash, role, wallet.strip()))


def current_user():
    return st.session_state.get("user")


def require_role(*roles):
    user = current_user()
    if not user or user["role"] not in roles:
        st.error("You don't have permission to access this section.")
        st.stop()
