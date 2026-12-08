from pathlib import Path

import pandas as pd
import streamlit as st

from components.ui import page_header
from config import BASE_DIR
from database.db import execute, query
from utils.auth import require_role
from utils.helpers import money


def _save_upload(upload):
    if not upload:
        return ""
    folder = BASE_DIR / "uploads"
    folder.mkdir(exist_ok=True)
    target = folder / upload.name.replace("..", "_").replace("/", "_").replace("\\", "_")
    target.write_bytes(upload.getbuffer())
    return str(target.relative_to(BASE_DIR))


def render_properties(user):
    page_header("Properties", "Manage your portfolio or find a place to call home.")
    if user["role"] in ("landlord", "admin"):
        owned = query("SELECT * FROM properties" + ("" if user["role"] == "admin" else " WHERE landlord_id=?") + " ORDER BY id DESC", () if user["role"] == "admin" else (user["id"],))
        add_tab, edit_tab = st.tabs(["Add property", "Edit or remove"])
        with add_tab:
            with st.form("add_property", clear_on_submit=True):
                c1, c2 = st.columns(2)
                name = c1.text_input("Property name")
                location = c2.text_input("Location")
                description = st.text_area("Description", height=90)
                c1, c2, c3 = st.columns(3)
                rent = c1.number_input("Monthly rent ($)", min_value=0.0, step=50.0)
                deposit = c2.number_input("Security deposit ($)", min_value=0.0, step=50.0)
                kind = c3.selectbox("Property type", ["Apartment", "House", "Condo", "Loft", "Studio", "Townhouse"])
                c1, c2, c3 = st.columns(3)
                bedrooms = c1.number_input("Bedrooms", min_value=0, max_value=20, value=1, step=1)
                status = c2.selectbox("Availability", ["Available", "Maintenance"])
                image = c3.file_uploader("Property image", type=["png", "jpg", "jpeg", "webp"])
                submit = st.form_submit_button("Add property", type="primary")
            if submit:
                if not name.strip() or not location.strip():
                    st.error("Property name and location are required.")
                else:
                    image_path = _save_upload(image)
                    execute("INSERT INTO properties(landlord_id,name,location,description,monthly_rent,security_deposit,property_type,bedrooms,image_path,status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (user["id"], name.strip(), location.strip(), description.strip(), rent, deposit, kind, bedrooms, image_path, status))
                    st.success("Property added to your portfolio.")
                    st.rerun()
        with edit_tab:
            if owned:
                selected_id = st.selectbox("Select a property", [p["id"] for p in owned], format_func=lambda value: next(f"{p['name']} · {p['location']}" for p in owned if p["id"] == value))
                item = next(p for p in owned if p["id"] == selected_id)
                with st.form("edit_property"):
                    c1, c2 = st.columns(2)
                    name = c1.text_input("Property name", item["name"])
                    location = c2.text_input("Location", item["location"])
                    description = st.text_area("Description", item["description"])
                    c1, c2, c3 = st.columns(3)
                    rent = c1.number_input("Monthly rent ($)", min_value=0.0, value=float(item["monthly_rent"]), step=50.0)
                    deposit = c2.number_input("Security deposit ($)", min_value=0.0, value=float(item["security_deposit"]), step=50.0)
                    kind = c3.selectbox("Property type", ["Apartment", "House", "Condo", "Loft", "Studio", "Townhouse"], index=["Apartment", "House", "Condo", "Loft", "Studio", "Townhouse"].index(item["property_type"]) if item["property_type"] in ["Apartment", "House", "Condo", "Loft", "Studio", "Townhouse"] else 0)
                    c1, c2 = st.columns(2)
                    bedrooms = c1.number_input("Bedrooms", min_value=0, max_value=20, value=int(item["bedrooms"]), step=1)
                    status_options = ["Available", "Rented", "Maintenance"]
                    current_status = c2.selectbox("Availability", status_options, index=status_options.index(item["status"]))
                    image = st.file_uploader("Replace image (optional)", type=["png", "jpg", "jpeg", "webp"])
                    save = st.form_submit_button("Save changes", type="primary")
                if save:
                    active = query("SELECT COUNT(*) AS n FROM rental_agreements WHERE property_id=? AND status='Active'", (selected_id,))[0]["n"]
                    if active and current_status != "Rented":
                        st.error("An active agreement requires this property to remain marked Rented.")
                    else:
                        image_path = _save_upload(image) if image else item["image_path"]
                        execute("UPDATE properties SET name=?,location=?,description=?,monthly_rent=?,security_deposit=?,property_type=?,bedrooms=?,image_path=?,status=? WHERE id=?",
                                (name.strip(), location.strip(), description.strip(), rent, deposit, kind, bedrooms, image_path, current_status, selected_id))
                        st.success("Property updated.")
                        st.rerun()
                agreements_count = query("SELECT COUNT(*) AS n FROM rental_agreements WHERE property_id=?", (selected_id,))[0]["n"]
                if agreements_count:
                    st.info("This property is referenced by an agreement and cannot be removed.")
                elif st.button("Delete selected property", key="delete_property"):
                    execute("DELETE FROM properties WHERE id=?", (selected_id,))
                    st.success("Property removed.")
                    st.rerun()
            else:
                st.info("Add a property to start building your portfolio.")

    if user["role"] == "tenant":
        available = query("SELECT * FROM properties WHERE status='Available' ORDER BY monthly_rent")
        filters = st.columns([1.5, 1, 1])
        location_filter = filters[0].text_input("Search by location", placeholder="Neighborhood or city")
        min_rent = filters[1].number_input("Minimum rent", min_value=0, value=0, step=100)
        max_rent = filters[2].number_input("Maximum rent", min_value=0, value=5000, step=100)
        available = [p for p in available if location_filter.lower() in p["location"].lower() and min_rent <= p["monthly_rent"] <= max_rent]
        if not available:
            st.info("No available properties match those filters.")
        for start in range(0, len(available), 2):
            cols = st.columns(2)
            for col, prop in zip(cols, available[start:start+2]):
                with col:
                    with st.container(border=True):
                        if prop["image_path"] and (BASE_DIR / prop["image_path"]).exists():
                            st.image(str(BASE_DIR / prop["image_path"]), use_container_width=True)
                        st.markdown(f"### {prop['name']}")
                        st.caption(f"{prop['location']} · {prop['bedrooms']} bed · {prop['property_type']}")
                        st.markdown(f"**{money(prop['monthly_rent'])} / month** · {money(prop['security_deposit'])} deposit")
                        st.write(prop["description"])
                        if st.button("Request an agreement", key=f"request_{prop['id']}", type="primary"):
                            exists = query("SELECT id FROM rental_agreements WHERE property_id=? AND tenant_id=? AND status IN ('Pending','Active')", (prop["id"], user["id"]))
                            if exists:
                                st.warning("You already have an open request for this property.")
                            else:
                                execute("INSERT INTO rental_agreements(property_id,landlord_id,tenant_id,monthly_rent,security_deposit,start_date,end_date,duration_months,status) VALUES(?,?,?,?,?,date('now'),date('now','+12 months'),12,'Pending')",
                                        (prop["id"], prop["landlord_id"], user["id"], prop["monthly_rent"], prop["security_deposit"]))
                                st.success("Agreement request sent to the landlord.")
                                st.rerun()

    if user["role"] in ("landlord", "admin"):
        if owned:
            st.subheader("Registered properties")
            st.dataframe(pd.DataFrame([{"ID": p["id"], "Property": p["name"], "Location": p["location"], "Type": p["property_type"], "Bedrooms": p["bedrooms"], "Rent / month": money(p["monthly_rent"]), "Status": p["status"]} for p in owned]), use_container_width=True, hide_index=True)
