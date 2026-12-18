"""QuakeMaster - Interactive earthquake data explorer."""

import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.session import require_login

from app_model.analytics import (
    load_earthquake_data,
    get_magnitude_category,
    magnitude_colour,
    get_data_quality
)
from app_model.feedback import show_page_feedback

from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Data Explorer | QuakeMaster",
    page_icon="📋",
    layout="wide"
)

require_login()

page_header("Data Explorer", "Search, filter and explore earthquake records.")


# LOAD DATA

conn = connect_database()

try:

    table = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'records'
    """).fetchone()

    if table is None:

        st.info(
            "No dataset available. Run load_data.py first."
        )

        st.stop()

    df = load_earthquake_data(conn)

finally:

    conn.close()


if df.empty:

    st.info("The earthquake dataset is empty.")

    st.stop()


# PREPARE DATA

total_records = len(df)

df["category"] = df["mag"].apply(
    get_magnitude_category
)

filtered = df.copy()


# RESET FILTERS

def reset_filters():

    for key in list(st.session_state.keys()):

        if key.startswith("data_filter_"):

            del st.session_state[key]


# FILTERS

st.sidebar.header("Data filters")

st.sidebar.button(
    "Reset filters",
    on_click=reset_filters,
    use_container_width=True
)


# SEARCH

search_column = st.sidebar.selectbox(
    "Search in",
    options=df.columns.tolist(),
    index=df.columns.tolist().index("place"),
    key="data_filter_column"
)

search_text = st.sidebar.text_input(
    "Search records",
    placeholder="Enter a search term...",
    key="data_filter_search"
)

if search_text:

    filtered = filtered[
        filtered[search_column]
        .astype(str)
        .str.contains(
            search_text,
            case=False,
            na=False,
            regex=False
        )
    ]


# REUSABLE NUMERICAL FILTER

def range_filter(data, column, label, key):

    values = df[column].dropna()

    if values.empty:
        return data

    minimum = float(values.min())
    maximum = float(values.max())

    if minimum == maximum:

        st.sidebar.caption(
            f"{label}: {minimum:.2f}"
        )

        return data

    selected = st.sidebar.slider(
        label,
        min_value=minimum,
        max_value=maximum,
        value=(minimum, maximum),
        key=key
    )

    # Keep missing values when the filter is unchanged.
    if selected != (minimum, maximum):

        data = data[
            data[column].between(*selected)
        ]

    return data


# MAGNITUDE FILTER

filtered = range_filter(
    filtered,
    "mag",
    "Magnitude range",
    "data_filter_magnitude"
)


# DEPTH FILTER

filtered = range_filter(
    filtered,
    "depth_km",
    "Depth range (km)",
    "data_filter_depth"
)


# DATE FILTER

valid_dates = df["time"].dropna()

if not valid_dates.empty:

    earliest = valid_dates.min().date()
    latest = valid_dates.max().date()

    date_range = st.sidebar.date_input(
        "Date range (UTC)",
        value=(earliest, latest),
        min_value=earliest,
        max_value=latest,
        key="data_filter_date"
    )

    if len(date_range) == 2:

        start, end = date_range

        if (start, end) != (earliest, latest):

            filtered = filtered[
                (filtered["time"].dt.date >= start)
                &
                (filtered["time"].dt.date <= end)
            ]

    else:

        st.sidebar.info("Select both dates.")


# MAGNITUDE CATEGORY FILTER

categories = [
    "Below 3.0",
    "3.0 - 3.9",
    "4.0 - 4.9",
    "5.0 - 5.9",
    "6.0 and above",
    "Unknown"
]

selected_categories = st.sidebar.multiselect(
    "Magnitude categories",
    options=categories,
    default=categories,
    key="data_filter_categories"
)

filtered = filtered[
    filtered["category"].isin(selected_categories)
]


# SORTING

left, right = st.columns(2)

sort_column = left.selectbox(
    "Sort by",
    options=filtered.columns.tolist(),
    index=filtered.columns.tolist().index("time"),
    key="data_filter_sort"
)

sort_order = right.selectbox(
    "Sort order",
    ["Descending", "Ascending"],
    key="data_filter_order"
)

filtered = filtered.sort_values(
    sort_column,
    ascending=(sort_order == "Ascending"),
    na_position="last"
)


# SUMMARY STATISTICS

st.divider()

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total records",
    f"{total_records:,}"
)

col2.metric(
    "Matching records",
    f"{len(filtered):,}"
)

average = filtered["mag"].mean()
maximum = filtered["mag"].max()

col3.metric(
    "Average magnitude",
    f"{average:.2f}" if pd.notna(average) else "N/A"
)

col4.metric(
    "Highest magnitude",
    f"{maximum:.1f}" if pd.notna(maximum) else "N/A"
)


# DISPLAY DATA

st.subheader("Earthquake records")

if filtered.empty:

    st.warning(
        "No records match your filters. "
        "Try changing or resetting them."
    )

else:

    st.caption(
        f"Showing {len(filtered):,} "
        f"of {total_records:,} earthquake records."
    )

    styled_data = filtered.style.map(
        magnitude_colour,
        subset=["mag"]
    )

    st.dataframe(
        styled_data,
        hide_index=True,
        height=500,

        column_config={

            "row_id": "Record ID",

            "place": "Location",

            "time": st.column_config.DatetimeColumn(
                "Date and time (UTC)",
                format="DD MMM YYYY, HH:mm"
            ),

            "mag": st.column_config.NumberColumn(
                "Magnitude",
                format="%.1f"
            ),

            "depth_km": st.column_config.NumberColumn(
                "Depth (km)",
                format="%.2f"
            ),

            "mag_type": "Magnitude type",

            "significance": "Significance",

            "tsunami": "Tsunami flag",

            "latitude": "Latitude",

            "longitude": "Longitude",

            "event_id": "USGS Event ID",

            "category": "Magnitude category"
        }
    )

    # DOWNLOAD FILTERED DATA

    csv = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download CSV",
        data=csv,
        file_name="quakemaster_earthquakes.csv",
        mime="text/csv"
    )


# DATA QUALITY REPORT

st.divider()

with st.expander("Data quality report"):

    st.write(
        "Review the completeness and quality "
        "of the available dataset."
    )

    quality = get_data_quality(
        df.drop(columns=["category"])
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Missing values",
        quality["missing_values"]
    )

    col2.metric(
        "Potential duplicates",
        quality["duplicates"]
    )

    col3.metric(
        "Complete records",
        quality["complete_records"]
    )

    missing = (
        df.drop(columns=["category"])
        .isna()
        .sum()
        .rename("Missing values")
    )

    missing = missing[missing > 0]

    if missing.empty:

        st.success("No missing values detected.")

    else:

        st.subheader("Missing values by column")

        st.bar_chart(
            missing,
            color="#F59E0B"
        )

    st.caption(
        "Missing values and duplicate rows are reported "
        "rather than automatically deleting observations."
    )


# DATA SOURCE

st.caption(
    "Data source: United States Geological Survey (USGS). "
    "The local dataset may contain manually edited records."
)

show_page_feedback("Data Explorer")

show_footer()