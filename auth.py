"""
Authentication utilities for BloodLink
"""

import streamlit as st
from utils.database import get_user_by_credentials


def check_auth():
    return st.session_state.get("logged_in", False)


def login(username: str, password: str) -> bool:
    user = get_user_by_credentials(username, password)
    if user:
        st.session_state.logged_in = True
        st.session_state.user_id = user["id"]
        st.session_state.user_role = user["role"]
        st.session_state.username = user["username"]
        st.session_state.user_email = user.get("email", "")
        # Set default page based on role
        role_home = {"admin": "admin", "donor": "donor", "patient": "patient"}
        st.session_state.current_page = role_home.get(user["role"], "landing")
        return True
    return False


def logout():
    for key in ["logged_in", "user_role", "user_id", "username", "user_email", "current_page"]:
        st.session_state[key] = None if key != "logged_in" else False
    st.session_state.current_page = "landing"
