import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import page_header
from database.db import query
from utils.helpers import money


def render_reports(user):
    page_header("Reports & analytics", "Portfolio performance and payment activity.")
    if user["role"] == "admin":
        props = query("SELECT * FROM properties")
        agreements = query("SELECT * FROM rental_agreements")
    elif user["role"] == "tenant":
        props = query("SELECT DISTINCT p.* FROM properties p JOIN rental_agreements a ON a.property_id=p.id WHERE a.tenant_id=?", (user["id"],))
        agreements = query("SELECT * FROM rental_agreements WHERE tenant_id=?", (user["id"],))
    else:
        props = query("SELECT * FROM properties WHERE landlord_id=?", (user["id"],))
        agreements = query("SELECT * FROM rental_agreements WHERE landlord_id=?", (user["id"],))
    prop_ids = tuple(p["id"] for p in props)
    payments = []
    if prop_ids:
        marks = ",".join("?" for _ in prop_ids)
        payment_sql = f"SELECT * FROM payments WHERE property_id IN ({marks})"
        payment_params = prop_ids
        if user["role"] == "tenant":
            payment_sql += " AND payer_id=?"
            payment_params = (*prop_ids, user["id"])
        payments = query(payment_sql + " ORDER BY created_at DESC", payment_params)
    total_income = sum(p["amount"] for p in payments if p["payment_type"] == "Rent" and p["payment_status"] in ("Completed", "Simulated"))
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Total properties", "Total agreements", "Total payments", "Rental income"], [len(props), len(agreements), len(payments), money(total_income)]):
        with col:
            col.metric(label, value)
    st.subheader("Rental statistics")
    c1, c2 = st.columns(2)
    with c1:
        if props:
            data = pd.DataFrame([dict(p) for p in props]).groupby("status", as_index=False).size()
            fig = px.pie(data, values="size", names="status", hole=.58, color="status", color_discrete_map={"Available":"#4b8df8", "Rented":"#41c98a", "Maintenance":"#e9ad52"})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#dce4ef", margin=dict(t=8,b=8,l=8,r=8), legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("No property data available.")
    with c2:
        if payments:
            data = pd.DataFrame([dict(p) for p in payments])
            data["month"] = data["created_at"].str[:7]
            chart = data.groupby(["month", "payment_type"], as_index=False)["amount"].sum()
            fig = px.bar(chart, x="month", y="amount", color="payment_type", barmode="group", color_discrete_sequence=["#4b8df8", "#41c98a", "#e9ad52"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#dce4ef", margin=dict(t=8,b=8,l=8,r=8), xaxis_title="", yaxis_title="Amount (USD)")
            fig.update_yaxes(gridcolor="#26303d")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Payments will appear here once recorded.")
    st.subheader("Property report")
    if props:
        st.dataframe(pd.DataFrame([{"Property ID":p["id"],"Property":p["name"],"Location":p["location"],"Rent / month":money(p["monthly_rent"]),"Status":p["status"]} for p in props]), use_container_width=True, hide_index=True)
        st.download_button("Download property report CSV", pd.DataFrame([dict(p) for p in props]).to_csv(index=False), "smartrent_properties.csv", "text/csv")
    st.subheader("Payment report")
    if payments:
        report = pd.DataFrame([{"Payment ID":p["id"],"Agreement ID":p["agreement_id"],"Property ID":p["property_id"],"Type":p["payment_type"],"Amount":p["amount"],"Status":p["payment_status"],"Date":p["created_at"]} for p in payments])
        st.dataframe(report, use_container_width=True, hide_index=True)
        st.download_button("Download payment report CSV", report.to_csv(index=False), "smartrent_payments.csv", "text/csv")
    else: st.info("No payment records available.")
