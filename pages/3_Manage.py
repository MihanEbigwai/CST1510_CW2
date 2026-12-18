"""QuakeMaster - Earthquake record management."""

import sqlite3

from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.session import require_admin

from app_model.records import (
    upgrade_record_sources,
    create_earthquake,
    edit_earthquake,
    remove_earthquake
)

from app_model.analytics import load_earthquake_data

from app_model.feedback import show_page_feedback
from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Manage Records | QuakeMaster",
    page_icon="🗂️",
    layout="wide"
)


# DATABASE AND PERMISSIONS

conn = connect_database()

try:

    require_admin(conn)

    username = st.session_state["username"]

    page_header("Manage Records", "Create, update and delete earthquake observations.")
    

    table = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'records'
    """).fetchone()

    if table is None:

        st.info("Run load_data.py to initialise the dataset.")

        st.stop()

    upgrade_record_sources(conn)

    df = load_earthquake_data(conn)


    # SUCCESS MESSAGES

    if "record_notice" in st.session_state:

        st.success(
            st.session_state.pop("record_notice")
        )


    # SUMMARY

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total records",
        len(df)
    )

    col2.metric(
        "Manual records",
        int((df["source"] == "Manual").sum())
    )

    col3.metric(
        "Modified records",
        int((df["source"] == "Modified").sum())
    )


    # MANAGEMENT TABS

    add_tab, edit_tab, delete_tab = st.tabs([
        "Add earthquake",
        "Edit records",
        "Delete record"
    ])


    # CREATE RECORD

    with add_tab:

        st.subheader("Add an earthquake")

        st.info(
            "New records will be identified as manually entered."
        )

        with st.form(
            "add_earthquake",
            clear_on_submit=True
        ):

            place = st.text_input(
                "Location"
            )

            col1, col2 = st.columns(2)

            magnitude = col1.number_input(
                "Magnitude",
                min_value=-2.0,
                max_value=10.0,
                value=3.0,
                step=0.1
            )

            depth = col2.number_input(
                "Depth (km)",
                min_value=-10.0,
                max_value=800.0,
                value=10.0
            )

            latitude = col1.number_input(
                "Latitude",
                min_value=-90.0,
                max_value=90.0,
                format="%.4f"
            )

            longitude = col2.number_input(
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                format="%.4f"
            )

            now = datetime.now(timezone.utc)

            date = col1.date_input(
                "Date (UTC)",
                value=now.date()
            )

            time = col2.time_input(
                "Time (UTC)",
                value=now.time().replace(tzinfo=None)
            )

            submitted = st.form_submit_button(
                "Add earthquake"
            )

        if submitted:

            values = {
                "place": place,
                "mag": magnitude,
                "depth_km": depth,
                "latitude": latitude,
                "longitude": longitude,
                "time": datetime.combine(date, time)
            }

            try:

                create_earthquake(
                    conn,
                    username,
                    values
                )

                st.session_state["record_notice"] = (
                    "Earthquake added successfully."
                )

                st.rerun()

            except (
                ValueError,
                PermissionError,
                sqlite3.Error
            ) as error:

                st.error(str(error))


    # UPDATE RECORDS

    with edit_tab:

        st.subheader("Edit earthquake records")

        st.caption(
            "Double-click a cell to edit its value, "
            "then save your changes."
        )

        search = st.text_input(
            "Search location",
            key="edit_search"
        )

        editable = df.copy()

        if search:

            editable = editable[
                editable["place"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        columns = [
            "row_id",
            "place",
            "mag",
            "depth_km",
            "latitude",
            "longitude",
            "time",
            "source"
        ]

        editable = editable[columns].copy()

        # Preserve an independent copy for comparison.

        original = editable.set_index("row_id")

        editable["time"] = editable["time"].dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        edited = st.data_editor(

            editable,

            hide_index=True,

            height=450,

            num_rows="fixed",

            disabled=["row_id", "source"],

            column_config={

                "row_id": "Record ID",

                "place": "Location",

                "mag": st.column_config.NumberColumn(
                    "Magnitude",
                    min_value=-2.0,
                    max_value=10.0,
                    format="%.1f"
                ),

                "depth_km": st.column_config.NumberColumn(
                    "Depth (km)",
                    min_value=-10.0,
                    max_value=800.0
                ),

                "latitude": st.column_config.NumberColumn(
                    "Latitude",
                    min_value=-90.0,
                    max_value=90.0,
                    format="%.4f"
                ),

                "longitude": st.column_config.NumberColumn(
                    "Longitude",
                    min_value=-180.0,
                    max_value=180.0,
                    format="%.4f"
                ),

                "time": "Date and time (UTC)",

                "source": "Source"
            }
        )

        confirm_edit = st.checkbox(
            "I confirm that I want to save these changes."
        )

        if st.button(
            "Save changes",
            disabled=not confirm_edit or editable.empty
        ):

            changed = 0
            errors = []

            for _, row in edited.iterrows():

                row_id = int(row["row_id"])

                previous = original.loc[row_id]

                fields = [
                    "place",
                    "mag",
                    "depth_km",
                    "latitude",
                    "longitude",
                    "time"
                ]

                old_values = previous[fields].copy()

                old_values["time"] = (
                    previous["time"].strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                    if pd.notna(previous["time"])
                    else None
                )

                new_values = row[fields]

                same_values = (
                    (old_values == new_values)
                    |
                    (
                        old_values.isna()
                        & new_values.isna()
                    )
                )

                if same_values.all():
                    continue

                try:

                    updated = edit_earthquake(
                        conn,
                        username,
                        row_id,
                        new_values.to_dict()
                    )

                    changed += updated

                except (
                    ValueError,
                    PermissionError,
                    sqlite3.Error
                ) as error:

                    errors.append(
                        f"Record {row_id}: {error}"
                    )

            if errors:

                st.warning(
                    f"{changed} records saved. "
                    f"{len(errors)} records could not be saved."
                )

                for error in errors:

                    st.error(error)

            elif changed:

                st.session_state["record_notice"] = (
                    f"{changed} records updated successfully."
                )

                st.rerun()

            else:

                st.info("No changes detected.")


    # DELETE RECORD

    with delete_tab:

        st.subheader("Delete an earthquake")

        st.warning(
            "Deleted records cannot be recovered "
            "through this interface."
        )

        if df.empty:

            st.info("There are no records to delete.")

        else:

            record_ids = df["row_id"].tolist()

            selected_id = st.selectbox(

                "Select a record",

                options=record_ids,

                format_func=lambda row_id: (
                    f"{row_id} — "
                    f"{df.loc[df['row_id'] == row_id, 'place'].iloc[0]}"
                )
            )

            selected = df[
                df["row_id"] == selected_id
            ]

            st.dataframe(

                selected[
                    [
                        "row_id",
                        "place",
                        "mag",
                        "depth_km",
                        "time",
                        "source"
                    ]
                ],

                hide_index=True
            )

            confirmed = st.checkbox(
                "I understand that this record will be deleted.",
                key=f"delete_confirm_{selected_id}"
            )

            if st.button(
                "Delete earthquake",
                disabled=not confirmed,
                type="primary"
            ):

                try:

                    deleted = remove_earthquake(
                        conn,
                        username,
                        int(selected_id)
                    )

                    if deleted:

                        st.session_state["record_notice"] = (
                            "Earthquake deleted successfully."
                        )

                        st.rerun()

                    else:

                        st.error("Record not found.")

                except (
                    PermissionError,
                    sqlite3.Error
                ) as error:

                    st.error(str(error))

finally:

    conn.close()

show_page_feedback("Manage Records")

show_footer()