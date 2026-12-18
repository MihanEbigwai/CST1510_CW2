"""QuakeMaster - Global earthquake exploration and analytics."""

import pandas as pd
import streamlit as st

from app_model.db import connect_database

from app_model.schema import (
    create_user_table,
    upgrade_user_table
)

from app_model.session import (
    init_session,
    log_in,
    log_out,
    is_admin
)

from app_model.users import (
    get_user,
    get_profile,
    login_user,
    register_user,
    password_requirements,
    valid_password
)

from app_model.analytics import (
    load_earthquake_data,
    get_summary,
    get_recent_earthquakes,
    get_daily_activity
)

from app_model.feedback import show_page_feedback

from app_model.ui import (
    show_brand,
    page_header,
    show_footer
)

from load_data import load_earthquakes

import time
from app_model.schema import create_security_tables
from app_model.security import (
    is_2fa_enabled,
    verify_login_code,
    use_recovery_code
)

# APPLICATION CONFIGURATION

st.set_page_config(
    page_title="QuakeMaster",
    page_icon="assets/logo.svg",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_session()

show_brand()


# PASSWORD REQUIREMENTS

def display_password_strength(password):

    requirements = password_requirements(password)

    score = sum(requirements.values())

    levels = [
        "Not entered",
        "Very weak",
        "Weak",
        "Moderate",
        "Good",
        "All requirements met"
    ]

    st.progress(
        score / len(requirements),
        text=f"Password strength: {levels[score]}"
    )

    for requirement, met in requirements.items():

        colour = "green" if met else "gray"

        icon = "✓" if met else "○"

        st.markdown(
            f":{colour}[{icon} {requirement}]"
        )

    if len(password.encode("utf-8")) > 72:

        st.error("Password is too long.")

    return valid_password(password)


# LOGIN

def show_login(conn):

    st.subheader("Welcome back")

    st.caption(
        "Log in to your QuakeMaster account."
    )

    with st.form(
        "login_form",
        clear_on_submit=True
    ):

        username = st.text_input(
            "Username",
            placeholder="Enter your username"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submitted = st.form_submit_button(
            "Log in",
            type="primary",
            use_container_width=True
        )

    if submitted:

        ok, message = login_user(
            conn,
            username,
            password
        )

        if not ok:

            st.error(message)

            return

        user = get_user(
            conn,
            username.strip()
        )

        if is_2fa_enabled(conn, user[1]):

            # Password accepted, but login is not complete.

            st.session_state["pending_2fa"] = user[1]

            st.session_state["2fa_attempts"] = 0

            st.session_state["2fa_expires"] = (
                time.time() + 300
            )

            st.rerun()

        else:

            log_in(user[1], user[3])

            st.rerun()

def show_2fa_verification(conn):

    username = st.session_state["pending_2fa"]

    st.subheader("Two-factor authentication")

    st.info(
        "Open Microsoft Authenticator and enter "
        "your six-digit QuakeMaster code."
    )

    if time.time() > st.session_state["2fa_expires"]:

        log_out()

        st.session_state["notice"] = (
            "Verification expired. Please log in again."
        )

        st.rerun()

    user = get_user(conn, username)

    if user is None or not is_2fa_enabled(conn, username):

        log_out()

        st.rerun()

    method = st.radio(
        "Verification method",
        [
            "Authenticator code",
            "Recovery code"
        ]
    )

    with st.form(
        "two_factor_login",
        clear_on_submit=True
    ):

        code = st.text_input(
            "Verification code",
            type="password"
        )

        submitted = st.form_submit_button(
            "Verify and log in",
            type="primary",
            use_container_width=True
        )

    if submitted:

        try:

            if method == "Authenticator code":

                key = st.secrets.get(
                    "TOTP_ENCRYPTION_KEY", ""
                )

                if not key:

                    st.error(
                        "Authenticator verification is unavailable. "
                        "Use a recovery code."
                    )

                    return

                valid = verify_login_code(
                    conn,
                    username,
                    code,
                    key
                )

            else:

                valid = use_recovery_code(
                    conn,
                    username,
                    code
                )

        except Exception:

            st.error(
                "Verification is unavailable. "
                "Try a recovery code."
            )

            return

        if valid:

            st.session_state.pop("pending_2fa", None)

            st.session_state.pop("2fa_attempts", None)

            st.session_state.pop("2fa_expires", None)

            log_in(user[1], user[3])

            st.rerun()

        else:

            st.session_state["2fa_attempts"] += 1

            remaining = (
                5 - st.session_state["2fa_attempts"]
            )

            if remaining <= 0:

                log_out()

                st.session_state["notice"] = (
                    "Too many incorrect codes. "
                    "Please log in again."
                )

                st.rerun()

            else:

                st.error(
                    f"Incorrect code. "
                    f"{remaining} attempts remaining."
                )

    if st.button("Cancel login"):

        log_out()

        st.rerun()


# REGISTRATION

def show_registration(conn):

    st.subheader("Create your account")

    st.caption(
        "Start exploring global earthquake data."
    )

    username = st.text_input(
        "Choose a username",
        key="register_username"
    )

    password = st.text_input(
        "Create a password",
        type="password",
        key="register_password"
    )

    password_valid = display_password_strength(
        password
    )

    confirmation = st.text_input(
        "Confirm password",
        type="password",
        key="register_confirmation"
    )

    passwords_match = (
        password == confirmation
        and password != ""
    )

    if confirmation:

        if passwords_match:

            st.markdown(":green[✓ Passwords match]")

        else:

            st.markdown(":red[Passwords do not match]")

    ready = (
        bool(username.strip())
        and password_valid
        and passwords_match
    )

    if st.button(
        "Create account",
        type="primary",
        disabled=not ready,
        use_container_width=True
    ):

        ok, message = register_user(
            conn,
            username,
            password
        )

        if ok:

            st.success(message)

        else:

            st.error(message)


# AUTHENTICATION PAGE

def authentication_page():

    conn = connect_database()

    try:

        st.title("QuakeMaster")

        st.caption(
            "GLOBAL EARTHQUAKE EXPLORATION & ANALYTICS"
        )

        st.divider()

        introduction, account = st.columns([1, 1])

        with introduction:

            st.header("Explore our dynamic planet.")

            st.write(
                "Discover earthquake activity around the "
                "world through interactive maps, statistical "
                "analysis and real earthquake observations."
            )

            st.markdown("""
            **Discover seismic activity**

            Explore earthquake locations and magnitudes.

            **Understand the data**

            Investigate patterns using interactive charts.

            **Ask better questions**

            Use our intelligent earthquake data assistant.
            """)

            st.caption(
                "Powered by USGS earthquake data."
            )

        with account:

            if "pending_2fa" in st.session_state:

                show_2fa_verification(conn)

            else:

                login_tab, registration_tab = st.tabs(
                ["Log in", "Create account"]
                )

            with login_tab:

                show_login(conn)

            with registration_tab:

                show_registration(conn)

        show_footer()

    finally:

        conn.close()


# FORMAT SUMMARY VALUES

def format_metric(value, decimals=1):

    if pd.isna(value):
        return "N/A"

    return f"{value:.{decimals}f}"


# HOME PAGE

def home_page():

    username = st.session_state["username"]

    page_header(
        f"Welcome, {username}!",
        "Discover, analyse and understand global seismic activity."
    )

    conn = connect_database()

    try:

        # Check whether the earthquake dataset exists.

        table = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'records'
        """).fetchone()

        if table is None:

            st.warning(
                "No earthquake dataset has been loaded."
            )

            st.info(
                "Run fetch_data.py and load_data.py "
                "to initialise the dataset."
            )

            return

        df = load_earthquake_data(conn)

        if df.empty:

            st.info("The earthquake dataset is empty.")

            return

        summary = get_summary(df)


        # SUMMARY STATISTICS

        st.subheader("Earthquake overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total earthquakes",
            f"{summary['total']:,}"
        )

        col2.metric(
            "Average magnitude",
            format_metric(
                summary["average_magnitude"],
                2
            )
        )

        col3.metric(
            "Highest magnitude",
            format_metric(
                summary["maximum_magnitude"]
            )
        )

        average_depth = format_metric(
            summary["average_depth"]
        )

        col4.metric(
            "Average depth",
            (
                f"{average_depth} km"
                if average_depth != "N/A"
                else "N/A"
            )
        )

        earliest = summary["earliest"]

        latest = summary["latest"]

        if pd.notna(earliest) and pd.notna(latest):

            st.caption(
                f"Dataset period: "
                f"{earliest:%d %b %Y} – "
                f"{latest:%d %b %Y} (UTC)"
            )


        # QUICK NAVIGATION

        st.divider()

        st.subheader("Explore QuakeMaster")

        col1, col2, col3, col4 = st.columns(4)

        with col1:

            with st.container(border=True):

                st.subheader("Data Explorer")

                st.write(
                    "Search and filter earthquake observations."
                )

                if st.button(
                    "Explore data",
                    use_container_width=True
                ):

                    st.switch_page("pages/1_Data.py")

        with col2:

            with st.container(border=True):

                st.subheader("Analytics")

                st.write(
                    "Discover patterns and statistical insights."
                )

                if st.button(
                    "View dashboard",
                    use_container_width=True
                ):

                    st.switch_page("pages/2_Dashboard.py")

        with col3:

            with st.container(border=True):

                st.subheader("World Map")

                st.write(
                    "Explore earthquake locations geographically."
                )

                if st.button(
                    "Open map",
                    use_container_width=True
                ):

                    st.switch_page("pages/5_World_Map.py")

        with col4:

            with st.container(border=True):

                st.subheader("Ask AI")

                st.write(
                    "Ask questions about your earthquake dataset."
                )

                if st.button(
                    "Start chatting",
                    use_container_width=True
                ):

                    st.switch_page("pages/4_Ask_AI.py")


        # ACTIVITY CHART

        st.divider()

        st.subheader("Recorded earthquake activity")

        daily = get_daily_activity(df)

        if not daily.empty:

            st.line_chart(
                daily.rename("Earthquakes"),
                color="#14B8A6"
            )

        else:

            st.info("No valid dates available.")

        st.caption(
            "Daily counts describe the available dataset, "
            "not every earthquake occurring worldwide."
        )


        # RECENT EARTHQUAKES

        st.subheader("Recent earthquakes")

        recent = get_recent_earthquakes(df)

        st.dataframe(
            recent[
                ["time", "place", "mag", "depth_km"]
            ],

            hide_index=True,

            column_config={

                "time": st.column_config.DatetimeColumn(
                    "Date and time (UTC)",
                    format="DD MMM YYYY, HH:mm"
                ),

                "place": "Location",

                "mag": st.column_config.NumberColumn(
                    "Magnitude",
                    format="%.1f"
                ),

                "depth_km": st.column_config.NumberColumn(
                    "Depth (km)",
                    format="%.1f"
                )
            }
        )


        # EDUCATIONAL INFORMATION

        with st.expander("Understanding earthquake data"):

            st.markdown("""
            **Magnitude**

            A measure of the size of an earthquake.

            **Depth**

            The distance below the Earth's surface
            where the earthquake originates.

            **Latitude and longitude**

            Coordinates used to locate earthquakes.

            **Significance**

            A USGS indicator of an earthquake's importance.

            QuakeMaster analyses historical observations.
            It does not predict future earthquakes.
            """)

    finally:

        conn.close()

    show_page_feedback("Home")

    show_footer()


# SIDEBAR ACCOUNT INFORMATION

def show_account(profile):

    name, role, picture, created_at = profile

    st.sidebar.divider()

    if picture:

        st.sidebar.image(
            picture,
            width=70
        )

    st.sidebar.markdown(f"**{name}**")

    st.sidebar.caption(
        "Administrator"
        if role == "admin"
        else "QuakeMaster member"
    )

    if st.sidebar.button(
        "Log out",
        use_container_width=True
    ):

        log_out()

        st.rerun()


# INITIALISE DATABASE AND VALIDATE ACCOUNT

conn = connect_database()

profile = None
admin = False

try:

    create_user_table(conn)

    upgrade_user_table(conn)

    create_security_tables(conn)

    # Initialise earthquake records if the table does not exist.
    table = conn.execute("""
    SELECT name FROM sqlite_master
    WHERE type = 'table' AND name = 'records'
    """).fetchone()

    if table is None:
        load_earthquakes(conn)

    if st.session_state["logged_in"]:

        username = st.session_state["username"]

        profile = get_profile(conn, username)

        if profile is None:

            log_out()

        else:

            admin = is_admin(conn, username)

            st.session_state["role"] = profile[1]

finally:

    conn.close()


# APPLICATION NOTICES

if "notice" in st.session_state:

    st.success(
        st.session_state.pop("notice")
    )


# NAVIGATION

if not st.session_state["logged_in"]:

    navigation = st.navigation(

        [
            st.Page(
                authentication_page,
                title="Welcome",
                default=True
            )
        ],

        position="hidden"
    )

else:

    pages = {

        "Overview": [

            st.Page(
                home_page,
                title="Home",
                icon=":material/home:",
                default=True
            )
        ],

        "Explore": [

            st.Page(
                "pages/1_Data.py",
                title="Data Explorer",
                icon=":material/table_chart:"
            ),

            st.Page(
                "pages/2_Dashboard.py",
                title="Analytics Dashboard",
                icon=":material/monitoring:"
            ),

            st.Page(
                "pages/5_World_Map.py",
                title="World Map",
                icon=":material/public:"
            ),

            st.Page(
                "pages/4_Ask_AI.py",
                title="Ask AI",
                icon=":material/chat:"
            )
        ],

        "Account": [

            st.Page(
                "pages/6_My_Profile.py",
                title="My Profile",
                icon=":material/person:"
            )
        ]
    }

    if admin:

        pages["Administration"] = [

            st.Page(
                "pages/3_Manage.py",
                title="Manage Records",
                icon=":material/database:"
            ),

            st.Page(
                "pages/7_Admin.py",
                title="Admin Panel",
                icon=":material/admin_panel_settings:"
            )
        ]

    navigation = st.navigation(pages)

    show_account(profile)


# RUN SELECTED PAGE

navigation.run()