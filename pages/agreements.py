import pandas as pd
import streamlit as st

from components.ui import page_header
from database.db import execute, query
from utils.helpers import money


def render_agreements(user):
    page_header("Rental Agreements", "Create, review, and track lease agreements.")
    if user["role"] in ("landlord", "admin"):
        property_sql = "SELECT * FROM properties WHERE status='Available'" + ("" if user["role"] == "admin" else " AND landlord_id=?")
        properties = query(property_sql, () if user["role"] == "admin" else (user["id"],))
        tenants = query("SELECT * FROM users WHERE role='tenant' AND is_active=1 ORDER BY name")
        with st.expander("Create a rental agreement", expanded=False):
            if not properties or not tenants:
                st.info("An available property and at least one active tenant are required.")
            else:
                with st.form("create_agreement"):
                    prop_id = st.selectbox("Property selection", [p["id"] for p in properties], format_func=lambda v: next(f"{p['name']} · {p['location']}" for p in properties if p["id"] == v))
                    prop = next(p for p in properties if p["id"] == prop_id)
                    tenant_id = st.selectbox("Tenant selection", [t["id"] for t in tenants], format_func=lambda v: next(f"{t['name']} ({t['email']})" for t in tenants if t["id"] == v))
                    st.caption(f"Landlord: {user['name']} · {user.get('wallet_address') or 'Wallet not connected'}")
                    c1, c2 = st.columns(2)
                    rent = c1.number_input("Monthly rent ($)", min_value=0.0, value=float(prop["monthly_rent"]), step=50.0)
                    deposit = c2.number_input("Security deposit ($)", min_value=0.0, value=float(prop["security_deposit"]), step=50.0)
                    c1, c2, c3 = st.columns(3)
                    start = c1.date_input("Start date")
                    end = c2.date_input("End date")
                    schedule = c3.selectbox("Payment schedule", ["Monthly", "Bi-weekly", "Quarterly"])
                    create = st.form_submit_button("Create agreement", type="primary")
                if create:
                    if end <= start:
                        st.error("End date must be after the start date.")
                    else:
                        months = max(1, (end.year-start.year)*12 + end.month-start.month + (end.day >= start.day))
                        execute("INSERT INTO rental_agreements(property_id,landlord_id,tenant_id,monthly_rent,security_deposit,start_date,end_date,duration_months,payment_schedule,status) VALUES(?,?,?,?,?,?,?,?,?,'Pending')",
                                (prop_id, prop["landlord_id"], tenant_id, rent, deposit, start.isoformat(), end.isoformat(), months, schedule))
                        st.success("Agreement created and marked pending.")
                        st.rerun()
    sql = "SELECT a.*,p.name AS property_name,l.name AS landlord_name,t.name AS tenant_name FROM rental_agreements a JOIN properties p ON p.id=a.property_id JOIN users l ON l.id=a.landlord_id JOIN users t ON t.id=a.tenant_id"
    params = ()
    if user["role"] == "landlord":
        sql += " WHERE a.landlord_id=?"; params = (user["id"],)
    elif user["role"] == "tenant":
        sql += " WHERE a.tenant_id=?"; params = (user["id"],)
    agreements = query(sql + " ORDER BY a.created_at DESC", params)
    if agreements:
        st.subheader("Existing agreements")
        st.dataframe(pd.DataFrame([{"Agreement ID": a["id"], "Property": a["property_name"], "Landlord": a["landlord_name"], "Tenant": a["tenant_name"], "Monthly rent": money(a["monthly_rent"]), "Deposit": money(a["security_deposit"]), "Start date": a["start_date"], "End date": a["end_date"], "Status": a["status"]} for a in agreements]), use_container_width=True, hide_index=True)
        manageable = [a for a in agreements if a["status"] in ("Pending", "Active") and user["role"] in ("landlord", "admin")]
        if manageable:
            st.subheader("Agreement actions")
            selected = st.selectbox("Agreement", [a["id"] for a in manageable], format_func=lambda value: next(f"#{a['id']} · {a['property_name']} · {a['status']}" for a in manageable if a["id"] == value))
            chosen = next(a for a in manageable if a["id"] == selected)
            left, right = st.columns(2)
            if chosen["status"] == "Pending" and left.button("Activate agreement", type="primary"):
                execute("UPDATE rental_agreements SET status='Active' WHERE id=?", (selected,))
                execute("UPDATE properties SET status='Rented' WHERE id=?", (chosen["property_id"],))
                st.success("Agreement activated. Deposit collection remains a separate payment step.")
                st.rerun()
            if right.button("Terminate agreement", disabled=chosen["status"] != "Active"):
                execute("UPDATE rental_agreements SET status='Terminated' WHERE id=?", (selected,))
                execute("UPDATE properties SET status='Available' WHERE id=?", (chosen["property_id"],))
                st.success("Agreement terminated. Any held deposit can be settled from Transactions.")
                st.rerun()
    else:
        st.info("No agreements to display yet.")
