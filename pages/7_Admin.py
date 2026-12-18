"""QuakeMaster - Administrator dashboard."""

import pandas as pd
import streamlit as st
import plotly.express as px

from app_model.db import connect_database
from app_model.session import require_admin

from app_model.schema import (
    upgrade_user_table,
    create_feedback_table,
    create_chat_table
)

from app_model.users import (
    list_user_profiles,
    change_user_role,
    admin_delete_user
)

from app_model.feedback import get_feedback_summary
from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Admin Panel | QuakeMaster",
    page_icon="🛡️",
    layout="wide"
)


# DATABASE AND PERMISSIONS

conn = connect_database()

try:

    require_admin(conn)

    upgrade_user_table(conn)
    create_feedback_table(conn)
    create_chat_table(conn)

    admin = st.session_state["username"]

    page_header("Admin Panel", "Manage users, permissions and application feedback.")


    # SUCCESS MESSAGES

    if "admin_notice" in st.session_state:

        st.success(
            st.session_state.pop("admin_notice")
        )


    # RETRIEVE USERS

    users = list_user_profiles(conn, admin)

    df = pd.DataFrame(
        users,
        columns=["Username", "Role", "Member since"]
    )


    # ADMIN STATISTICS

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total accounts",
        len(df)
    )

    col2.metric(
        "Administrators",
        int((df["Role"] == "admin").sum())
    )

    col3.metric(
        "Regular users",
        int((df["Role"] == "user").sum())
    )

    st.divider()


    # ADMINISTRATION TABS

    users_tab, feedback_tab = st.tabs([
        "User Management",
        "Application Feedback"
    ])


    # USER MANAGEMENT

    with users_tab:

        st.subheader("Registered users")

        search = st.text_input(
            "Search users",
            placeholder="Enter a username..."
        )

        filtered = df.copy()

        if search:

            filtered = filtered[
                filtered["Username"].str.contains(
                    search,
                    case=False,
                    regex=False
                )
            ]

        st.dataframe(
            filtered,
            hide_index=True,
            use_container_width=True
        )

        st.divider()

        st.subheader("Manage account")

        # Administrators cannot manage their own account here.

        other_users = df[
            df["Username"] != admin
        ]["Username"].tolist()

        if not other_users:

            st.info("There are no other accounts to manage.")

        else:

            selected_user = st.selectbox(
                "Select an account",
                options=other_users
            )

            current_role = df.loc[
                df["Username"] == selected_user,
                "Role"
            ].iloc[0]

            st.write(
                "**Current role:**",
                current_role.capitalize()
            )


            # CHANGE USER ROLE

            with st.expander("Change account role"):

                roles = ["user", "admin"]

                new_role = st.selectbox(
                    "New role",
                    options=roles,
                    index=roles.index(current_role),
                    key=f"role_{selected_user}"
                )

                st.caption(
                    "Administrators can manage users "
                    "and earthquake records."
                )

                confirmed = st.checkbox(
                    "Confirm role change",
                    key=f"role_confirm_{selected_user}"
                )

                if st.button(
                    "Save role",
                    disabled=(
                        not confirmed
                        or new_role == current_role
                    )
                ):

                    try:

                        updated = change_user_role(
                            conn,
                            admin,
                            selected_user,
                            new_role
                        )

                        if updated:

                            st.session_state["admin_notice"] = (
                                f"Role updated for {selected_user}."
                            )

                            st.rerun()

                        else:

                            st.error("Account not found.")

                    except (PermissionError, ValueError) as error:

                        st.error(str(error))


            # DELETE ACCOUNT

            with st.expander("Delete account"):

                st.warning(
                    "Deleting an account is permanent. "
                    "Associated chat history and feedback "
                    "will also be removed."
                )

                confirmed = st.checkbox(
                    f"Confirm deletion of {selected_user}",
                    key=f"delete_{selected_user}"
                )

                if st.button(
                    "Delete account",
                    disabled=not confirmed,
                    type="primary"
                ):

                    try:

                        deleted = admin_delete_user(
                            conn,
                            admin,
                            selected_user
                        )

                        if deleted:

                            st.session_state["admin_notice"] = (
                                f"{selected_user} was deleted."
                            )

                            st.rerun()

                        else:

                            st.error("Account not found.")

                    except (PermissionError, ValueError) as error:

                        st.error(str(error))


    # APPLICATION FEEDBACK

    with feedback_tab:

        st.subheader("Page ratings")

        st.caption(
            "Review how users rate different pages "
            "within QuakeMaster."
        )

        feedback = get_feedback_summary(conn, admin)

        if feedback.empty:

            st.info("No page ratings have been submitted.")

        else:

            total_ratings = int(
                feedback["Ratings"].sum()
            )

            average_rating = conn.execute("""
                SELECT AVG(rating)
                FROM page_feedback
            """).fetchone()[0]

            highest_rated = feedback.iloc[0]["Page"]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total ratings",
                total_ratings
            )

            col2.metric(
                "Average rating",
                f"{average_rating:.2f}/5"
            )

            col3.metric(
                "Highest rated page",
                highest_rated
            )


            # PAGE RATINGS CHART

            fig = px.bar(
                feedback,
                x="Average",
                y="Page",
                orientation="h",
                color_discrete_sequence=["#14B8A6"],
                range_x=[0, 5],
                text="Average",
                labels={
                    "Average": "Average rating",
                    "Page": "Application page"
                }
            )

            fig.update_yaxes(
                autorange="reversed"
            )

            fig.update_layout(
                height=400,
                margin=dict(l=20, r=20, t=20, b=20)
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.dataframe(
                feedback,
                hide_index=True,
                use_container_width=True
            )


        # AI ASSISTANT FEEDBACK

        st.divider()

        st.subheader("AI assistant feedback")

        st.caption(
            "Review user satisfaction with AI-generated answers."
        )

        positive, negative = conn.execute("""
            SELECT
                COUNT(CASE WHEN feedback = 1 THEN 1 END),
                COUNT(CASE WHEN feedback = 0 THEN 1 END)
            FROM chat_history
        """).fetchone()

        total = positive + negative

        satisfaction = (
            positive / total * 100
            if total else 0
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Positive ratings",
            positive
        )

        col2.metric(
            "Negative ratings",
            negative
        )

        col3.metric(
            "Positive feedback",
            f"{satisfaction:.1f}%" if total else "N/A"
        )

        if total:

            ai_feedback = pd.DataFrame({
                "Feedback": [
                    "Positive",
                    "Negative"
                ],
                "Count": [
                    positive,
                    negative
                ]
            })

            fig = px.pie(
                ai_feedback,
                names="Feedback",
                values="Count",
                color="Feedback",
                color_discrete_map={
                    "Positive": "#22C55E",
                    "Negative": "#EF4444"
                },
                hole=0.55
            )

            fig.update_layout(
                height=350,
                margin=dict(l=20, r=20, t=20, b=20),
                legend_title_text=""
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.info("No AI answers have been rated yet.")


finally:

    conn.close()

show_footer()