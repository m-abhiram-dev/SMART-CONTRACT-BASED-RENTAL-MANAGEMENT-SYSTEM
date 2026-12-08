import streamlit as st


def render_sidebar(user):
    st.sidebar.markdown('<div class="brand">Smart<span>Rent</span></div><div class="sidebar-caption">Rental operations</div>', unsafe_allow_html=True)
    st.sidebar.markdown(f"**{user['name']}**  \n<span class='muted'>{user['role'].title()}</span>", unsafe_allow_html=True)
    st.sidebar.divider()
    base = ["Dashboard", "Properties", "Rental Agreements", "Smart Contracts", "Transactions", "Reports"]
    if user["role"] == "admin":
        base.append("User Management")
    selected = st.sidebar.radio("Navigation", base, label_visibility="collapsed")
    st.sidebar.divider()
    if st.sidebar.button("Log out", use_container_width=True):
        st.session_state.pop("user", None)
        st.rerun()
    return selected
