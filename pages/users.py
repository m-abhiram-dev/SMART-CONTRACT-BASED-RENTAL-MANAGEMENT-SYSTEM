import re

import pandas as pd
import streamlit as st

from components.ui import page_header
from database.db import execute, query
from utils.auth import require_role


def render_users(user):
    require_role("admin")
    page_header("User management", "Review registered accounts and manage access.")
    users = query("SELECT id,name,email,role,wallet_address,is_active,created_at FROM users ORDER BY created_at DESC")
    if users:
        st.dataframe(pd.DataFrame([dict(row) for row in users]), use_container_width=True, hide_index=True)
    candidates = [u for u in users if u["id"] != user["id"]]
    if candidates:
        selected = st.selectbox("Select account", [u["id"] for u in candidates], format_func=lambda v: next(f"{u['name']} · {u['email']}" for u in candidates if u["id"] == v))
        target = next(u for u in candidates if u["id"] == selected)
        left, right = st.columns(2)
        new_role = left.selectbox("Role", ["admin", "landlord", "tenant"], index=["admin", "landlord", "tenant"].index(target["role"]))
        active = right.toggle("Account active", value=bool(target["is_active"]))
        wallet = st.text_input("Wallet address", value=target["wallet_address"] or "", key=f"wallet_{selected}")
        if st.button("Save user changes", type="primary"):
            if wallet and not re.fullmatch(r"0x[0-9a-fA-F]{40}", wallet):
                st.error("Enter a 42-character hexadecimal wallet address starting with 0x.")
            else:
                execute("UPDATE users SET role=?,is_active=?,wallet_address=? WHERE id=?", (new_role, int(active), wallet, selected))
                st.success("User access and wallet updated.")
                st.rerun()
