import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import date

from components.ui import metric_card, page_header
from database.db import query
from utils.helpers import money


@st.cache_data(ttl=30)
def _status_counts():
    return pd.DataFrame([dict(row) for row in query("SELECT status,COUNT(*) AS count FROM properties GROUP BY status")])


def render_dashboard(user):
    role = user["role"]
    page_header("Dashboard", f"Good to see you, {user['name'].split()[0]}. Here is your rental portfolio at a glance.")
    if role == "tenant":
        agreements = query("SELECT a.*,p.name AS property_name,p.location FROM rental_agreements a JOIN properties p ON p.id=a.property_id WHERE a.tenant_id=? ORDER BY a.created_at DESC", (user["id"],))
        payments = query("SELECT COALESCE(SUM(amount),0) AS total FROM payments WHERE payer_id=? AND payment_type='Rent'", (user["id"],))[0]["total"]
        upcoming = sum(1 for a in agreements if a["status"] == "Active")
        cols = st.columns(3)
        for col, label, value, note in zip(cols, ["Active agreements", "Rent paid", "Upcoming payments"], [sum(a["status"] == "Active" for a in agreements), money(payments), upcoming], ["Current leases", "Recorded to date", "Next 30 days"]):
            with col: metric_card(label, value, note)
        st.subheader("My rental agreements")
        if agreements:
            st.dataframe(pd.DataFrame([{"Property": a["property_name"], "Location": a["location"], "Monthly rent": money(a["monthly_rent"]), "Ends": a["end_date"], "Status": a["status"]} for a in agreements]), use_container_width=True, hide_index=True)
        else:
            st.info("No agreements yet. Browse available properties to get started.")
        return

    where = "" if role == "admin" else " WHERE landlord_id=?"
    params = () if role == "admin" else (user["id"],)
    props = query("SELECT * FROM properties" + where + " ORDER BY created_at DESC", params)
    agreements = query("SELECT * FROM rental_agreements" + ("" if role == "admin" else " WHERE landlord_id=?"), params)
    users_count = query("SELECT COUNT(*) AS n FROM users")[0]["n"]
    prop_ids = tuple(p["id"] for p in props)
    income = 0
    pending = 0
    if prop_ids:
        marks = ",".join("?" for _ in prop_ids)
        payments = query(f"SELECT COALESCE(SUM(amount),0) AS total FROM payments WHERE payment_type='Rent' AND payment_status='Completed' AND property_id IN ({marks})", prop_ids)
        income = payments[0]["total"]
        paid_this_month = query(f"SELECT COUNT(DISTINCT agreement_id) AS n FROM payments WHERE payment_type='Rent' AND substr(created_at,1,7)=? AND property_id IN ({marks})", (date.today().strftime("%Y-%m"), *prop_ids))[0]["n"]
        active_count = sum(a["status"] == "Active" for a in agreements)
        pending = max(0, active_count - paid_this_month)
    total_props = len(props)
    available = sum(p["status"] == "Available" for p in props)
    rented = sum(p["status"] == "Rented" for p in props)
    active = sum(a["status"] == "Active" for a in agreements)
    cards = [("Total properties", total_props, "Registered portfolio"), ("Available", available, "Ready to lease"), ("Rented", rented, "Currently occupied"), ("Active agreements", active, "Live rental contracts"), ("Rental income", money(income), "Recorded rent payments"), ("Pending agreements", pending, "Awaiting activation")]
    for row in range(0, 6, 3):
        cols = st.columns(3)
        for col, (label, value, note) in zip(cols, cards[row:row+3]):
            with col: metric_card(label, value, note)
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        st.subheader("Property status overview")
        status = pd.DataFrame([dict(p) for p in props])
        if not status.empty:
            fig = px.pie(status, names="status", hole=.66, color="status", color_discrete_map={"Available":"#4b8df8", "Rented":"#41c98a", "Maintenance":"#e9ad52"})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#dce4ef", margin=dict(t=8,b=8,l=8,r=8), legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Add a property to see the portfolio breakdown.")
    with right:
        st.subheader("Monthly payment overview")
        payment_scope = "" if role == "admin" else f" AND property_id IN ({','.join('?' for _ in prop_ids)})"
        rows = query("SELECT substr(created_at,1,7) AS month, SUM(amount) AS total FROM payments WHERE payment_type='Rent'" + payment_scope + " GROUP BY month ORDER BY month DESC LIMIT 6", () if role == "admin" else prop_ids)
        data = pd.DataFrame([dict(r) for r in rows]).sort_values("month") if rows else pd.DataFrame()
        if not data.empty:
            fig = px.bar(data, x="month", y="total", color_discrete_sequence=["#4b8df8"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#dce4ef", margin=dict(t=8,b=8,l=8,r=8), xaxis_title="", yaxis_title="Amount (USD)", showlegend=False)
            fig.update_xaxes(showgrid=False); fig.update_yaxes(gridcolor="#26303d")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Payment activity will appear here.")
    st.subheader("Property portfolio")
    if props:
        st.dataframe(pd.DataFrame([{"Property": p["name"], "Location": p["location"], "Type": p["property_type"], "Rent / month": money(p["monthly_rent"]), "Status": p["status"]} for p in props]), use_container_width=True, hide_index=True)
    st.subheader("Recent activity")
    if prop_ids:
        marks = ",".join("?" for _ in prop_ids)
        activity = query(f"SELECT p.name AS property_name,payments.payment_type,payments.amount,payments.payment_status,payments.created_at FROM payments JOIN properties p ON p.id=payments.property_id WHERE payments.property_id IN ({marks}) ORDER BY payments.created_at DESC LIMIT 5", prop_ids)
    else:
        activity = []
    if activity:
        st.dataframe(pd.DataFrame([{"Property": r["property_name"], "Activity": r["payment_type"], "Amount": money(r["amount"]), "Status": r["payment_status"], "Date": r["created_at"]} for r in activity]), use_container_width=True, hide_index=True)
    else:
        st.caption("No recent activity.")
    if role == "admin": st.caption(f"System accounts: {users_count}")
