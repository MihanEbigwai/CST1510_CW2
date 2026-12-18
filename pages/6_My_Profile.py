"""QuakeMaster - Profile and account security."""

import streamlit as st

from app_model.db import connect_database

from app_model.session import (
    require_login,
    log_out
)

from app_model.schema import (
    upgrade_user_table,
    create_security_tables
)

from app_model.users import (
    get_user,
    get_profile,
    save_profile_picture,
    remove_profile_picture,
    change_password,
    password_requirements,
    valid_password,
    is_valid_hash
)

from app_model.security import (
    generate_secret,
    generate_qr_code,
    is_2fa_enabled,
    enable_2fa,
    disable_2fa
)

from app_model.feedback import show_page_feedback

from app_model.ui import page_header, show_footer


require_login()

username = st.session_state["username"]

conn = connect_database()

try:

    upgrade_user_table(conn)

    create_security_tables(conn)

    profile = get_profile(conn, username)

    if profile is None:

        log_out()

        st.rerun()

    name, role, picture, created_at = profile

    page_header(
        "My Profile",
        "Manage your account and security preferences."
    )

    if "profile_notice" in st.session_state:

        st.success(
            st.session_state.pop("profile_notice")
        )


    # PROFILE INFORMATION

    left, right = st.columns([1, 3])

    with left:

        if picture:

            st.image(picture, width=150)

        else:

            st.markdown("# 👤")

        uploaded = st.file_uploader(
            "Change profile picture",
            type=["jpg", "jpeg", "png"]
        )

        if uploaded is not None:

            if st.button("Save picture"):

                try:

                    save_profile_picture(
                        conn,
                        username,
                        uploaded.getvalue()
                    )

                    st.session_state["profile_notice"] = (
                        "Profile picture updated."
                    )

                    st.rerun()

                except ValueError as error:

                    st.error(str(error))

        if picture:

            if st.button("Remove picture"):

                remove_profile_picture(conn, username)

                st.rerun()


    with right:

        st.header(name)

        st.write(
            "**Account role:**",
            role.capitalize()
        )

        st.write(
            "**Member since:**",
            created_at or "Unknown"
        )


    # ACCOUNT SECURITY

    st.divider()

    st.subheader("Account security")


    # CHANGE PASSWORD

    with st.expander("Change password"):

        current = st.text_input(
            "Current password",
            type="password"
        )

        new = st.text_input(
            "New password",
            type="password"
        )

        requirements = password_requirements(new)

        score = sum(requirements.values())

        st.progress(
            score / len(requirements),
            text=f"{score}/5 requirements met"
        )

        for requirement, met in requirements.items():

            colour = "green" if met else "gray"

            icon = "✓" if met else "○"

            st.markdown(
                f":{colour}[{icon} {requirement}]"
            )

        confirm = st.text_input(
            "Confirm new password",
            type="password"
        )

        if confirm:

            if new == confirm:

                st.markdown(":green[Passwords match]")

            else:

                st.markdown(":red[Passwords do not match]")

        if st.button(
            "Update password",
            disabled=not (
                current
                and valid_password(new)
                and new == confirm
            )
        ):

            ok, message = change_password(
                conn,
                username,
                current,
                new
            )

            if ok:

                log_out()

                st.session_state["notice"] = (
                    "Password updated. Please log in again."
                )

                st.rerun()

            else:

                st.error(message)


    # TWO-FACTOR AUTHENTICATION

    st.divider()

    st.subheader("Two-factor authentication")

    enabled = is_2fa_enabled(conn, username)

    if enabled:

        st.success("Two-factor authentication is enabled.")

    else:

        st.info("Two-factor authentication is disabled.")

    st.caption(
        "Add an extra layer of security using "
        "Microsoft Authenticator or another compatible "
        "authenticator application."
    )


    # SHOW NEW RECOVERY CODES

    if "new_recovery_codes" in st.session_state:

        codes = st.session_state["new_recovery_codes"]

        st.warning(
            "Save these recovery codes somewhere safe. "
            "Each code can only be used once."
        )

        st.code(
            "\n".join(codes),
            language="text"
        )

        st.download_button(
            "Download recovery codes",
            data="\n".join(codes),
            file_name="quakemaster_recovery_codes.txt",
            mime="text/plain"
        )

        if st.button("I have saved my recovery codes"):

            st.session_state.pop("new_recovery_codes", None)

            st.rerun()


    # ENABLE 2FA

    if not enabled:

        try:

            key = st.secrets.get(
                "TOTP_ENCRYPTION_KEY", ""
            )

        except FileNotFoundError:

            key = ""

        if not key:

            st.warning(
                "Two-factor authentication setup "
                "has not been configured."
            )

        else:

            setup_password = st.text_input(
                "Confirm your password to enable 2FA",
                type="password"
            )

            if st.button("Set up authenticator"):

                user = get_user(conn, username)

                if not is_valid_hash(
                    setup_password,
                    user[2]
                ):

                    st.error("Incorrect password.")

                else:

                    st.session_state["2fa_setup_secret"] = (
                        generate_secret()
                    )

            if "2fa_setup_secret" in st.session_state:

                secret = st.session_state["2fa_setup_secret"]

                st.write(
                    "1. Open Microsoft Authenticator.\n\n"
                    "2. Add a new account.\n\n"
                    "3. Choose the option for another account "
                    "and scan this QR code."
                )

                st.image(
                    generate_qr_code(username, secret),
                    width=230
                )

                with st.expander("Enter setup key manually"):

                    st.code(secret, language="text")

                code = st.text_input(
                    "Enter the six-digit code",
                    max_chars=6
                )

                if st.button("Activate 2FA"):

                    try:

                        recovery_codes = enable_2fa(
                            conn,
                            username,
                            secret,
                            code,
                            key
                        )

                        st.session_state.pop(
                            "2fa_setup_secret",
                            None
                        )

                        st.session_state["new_recovery_codes"] = (
                            recovery_codes
                        )

                        st.rerun()

                    except ValueError as error:

                        st.error(str(error))

                    except Exception:

                        st.error(
                            "Could not activate 2FA. "
                            "Check the encryption configuration."
                        )

                if st.button("Cancel setup"):

                    st.session_state.pop(
                        "2fa_setup_secret",
                        None
                    )

                    st.rerun()


    # DISABLE 2FA

    else:

        with st.expander("Disable two-factor authentication"):

            st.warning(
                "Disabling 2FA removes the additional "
                "authentication requirement and invalidates "
                "your recovery codes."
            )

            password = st.text_input(
                "Confirm your password",
                type="password",
                key="disable_2fa_password"
            )

            confirmed = st.checkbox(
                "I want to disable two-factor authentication."
            )

            if st.button(
                "Disable 2FA",
                disabled=not confirmed or not password
            ):

                if disable_2fa(
                    conn,
                    username,
                    password
                ):

                    st.session_state.pop(
                        "new_recovery_codes",
                        None
                    )

                    st.session_state["profile_notice"] = (
                        "Two-factor authentication disabled."
                    )

                    st.rerun()

                else:

                    st.error("Incorrect password.")


    # SECURITY OVERVIEW

    st.divider()

    st.subheader("Your account protection")

    st.write("✓ Bcrypt password hashing")

    st.write("✓ Temporary account lockout")

    st.write("✓ Password verification")

    if enabled:

        st.write("✓ Two-factor authentication")

    else:

        st.write("○ Two-factor authentication not enabled")


finally:

    conn.close()


show_page_feedback("My Profile")

show_footer()