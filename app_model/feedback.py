"""Page feedback and rating management."""

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.schema import create_feedback_table
from app_model.session import is_admin


def get_rating(conn, username, page):
    """Retrieve a user's existing page rating."""

    result = conn.execute("""
        SELECT rating
        FROM page_feedback
        WHERE username = ? AND page = ?
    """, (username, page)).fetchone()

    return result[0] if result else None


def save_rating(conn, username, page, rating):
    """Save or update a page rating."""

    if rating not in range(1, 6):
        raise ValueError("Rating must be between 1 and 5.")

    conn.execute("""
        INSERT INTO page_feedback (
            username, page, rating
        )
        VALUES (?, ?, ?)

        ON CONFLICT(username, page) DO UPDATE SET
            rating = excluded.rating,
            updated_at = CURRENT_TIMESTAMP
    """, (username, page, rating))

    conn.commit()


def get_feedback_summary(conn, username):
    """Retrieve average page ratings for administrators."""

    if not is_admin(conn, username):
        raise PermissionError(
            "Administrator permissions required."
        )

    return pd.read_sql_query("""
        SELECT
            page AS Page,
            COUNT(*) AS Ratings,
            ROUND(AVG(rating), 2) AS Average
        FROM page_feedback
        GROUP BY page
        ORDER BY Average DESC
    """, conn)


def show_page_feedback(page):
    """Display a reusable star rating widget."""

    if not st.session_state.get("logged_in"):
        return

    username = st.session_state["username"]

    conn = connect_database()

    try:

        create_feedback_table(conn)

        previous = get_rating(conn, username, page)

        st.divider()

        st.caption("Help us improve QuakeMaster.")

        st.write("How would you rate this page?")

        key = f"page_rating_{username}_{page}"

        if key not in st.session_state:

            st.session_state[key] = (
                previous - 1
                if previous is not None
                else None
            )

        rating = st.feedback(
            "stars",
            key=key
        )

        if rating is not None:

            stars = rating + 1

            if stars != previous:

                save_rating(
                    conn,
                    username,
                    page,
                    stars
                )

                st.success("Thank you for your feedback!")

    finally:

        conn.close()