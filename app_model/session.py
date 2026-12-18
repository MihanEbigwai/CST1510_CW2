"""
session.py - Week 11: remember who is logged in. (st.session_state survives page reruns.)
"""

import streamlit as st
from app_model.db import connect_database


def init_session():
    """Make sure the three login values exist."""
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.session_state["role"] = ""


def log_in(username, role):
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role


def log_out():
    """Clear the authenticated user's session."""

    st.session_state.clear()

    init_session()


def require_login():
    """Check that the user has an active account."""

    init_session()

    if not st.session_state.get("logged_in"):

        st.warning("Please log in to continue.")

        st.stop()

    username = st.session_state.get("username")

    conn = connect_database()

    try:

        user = conn.execute(
            "SELECT role FROM users WHERE username = ?",
            (username,)
        ).fetchone()

    finally:

        conn.close()

    if user is None:

        log_out()

        st.rerun()

    st.session_state["role"] = user[0]

def is_admin(conn, username):
    """Check the user's current role in the database."""

    user = conn.execute(
        "SELECT role FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    return user is not None and user[0] == "admin"


def require_admin(conn):
    """Restrict a page to administrators."""

    require_login()

    username = st.session_state["username"]

    if not is_admin(conn, username):

        st.error(
            "You need administrator permissions "
            "to access this page."
        )

        st.stop()