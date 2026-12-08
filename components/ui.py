import streamlit as st


def page_header(title, subtitle=""):
    st.title(title)
    if subtitle:
        st.markdown(f"<div class='muted' style='margin-top:-.55rem;margin-bottom:1.2rem'>{subtitle}</div>", unsafe_allow_html=True)


def metric_card(label, value, note=""):
    st.markdown(f"<div class='metric-card'><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div><div class='metric-note'>{note}</div></div>", unsafe_allow_html=True)
