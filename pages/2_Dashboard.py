"""QuakeMaster - Earthquake analytics dashboard."""

import pandas as pd
import streamlit as st
import plotly.express as px

from app_model.db import connect_database
from app_model.session import require_login

from app_model.analytics import (
    load_earthquake_data,
    get_summary,
    get_daily_activity,
    get_magnitude_category,
    get_descriptive_statistics,
    get_correlation,
    get_insights,
    MAGNITUDE_COLOURS
)
from app_model.feedback import show_page_feedback

from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Dashboard | QuakeMaster",
    page_icon="📊",
    layout="wide"
)

require_login()

page_header("Analytics Dashboard", "Discover patterns and relationships in earthquake data.")


# LOAD DATA

conn = connect_database()

try:

    table = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
        AND name = 'records'
    """).fetchone()

    if table is None:

        st.info("No earthquake dataset has been loaded.")
        st.stop()

    df = load_earthquake_data(conn)

finally:

    conn.close()


if df.empty:

    st.info("No earthquake records available.")
    st.stop()


# DASHBOARD FILTERS

st.sidebar.header("Dashboard filters")

filtered = df.copy()


def apply_range_filter(data, column, label):

    values = df[column].dropna()

    if values.empty:
        return data

    minimum = float(values.min())
    maximum = float(values.max())

    if minimum == maximum:
        return data

    selected = st.sidebar.slider(
        label,
        min_value=minimum,
        max_value=maximum,
        value=(minimum, maximum)
    )

    if selected == (minimum, maximum):
        return data

    return data[data[column].between(*selected)]


filtered = apply_range_filter(
    filtered,
    "mag",
    "Magnitude range"
)

filtered = apply_range_filter(
    filtered,
    "depth_km",
    "Depth range (km)"
)


# DATE FILTER

dates = df["time"].dropna()

if not dates.empty:

    earliest = dates.min().date()
    latest = dates.max().date()

    selected_dates = st.sidebar.date_input(
        "Date range (UTC)",
        value=(earliest, latest),
        min_value=earliest,
        max_value=latest
    )

    if len(selected_dates) == 2:

        start, end = selected_dates

        if (start, end) != (earliest, latest):

            filtered = filtered[
                (filtered["time"].dt.date >= start)
                &
                (filtered["time"].dt.date <= end)
            ]


if filtered.empty:

    st.warning("No earthquakes match the selected filters.")
    st.stop()


filtered = filtered.copy()

filtered["category"] = filtered["mag"].apply(
    get_magnitude_category
)

st.sidebar.metric(
    "Matching records",
    len(filtered)
)


# SUMMARY STATISTICS

summary = get_summary(filtered)


def format_value(value, decimals=2):

    return (
        f"{value:.{decimals}f}"
        if pd.notna(value)
        else "N/A"
    )


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Earthquakes",
    f"{summary['total']:,}"
)

col2.metric(
    "Mean magnitude",
    format_value(summary["average_magnitude"])
)

col3.metric(
    "Highest magnitude",
    format_value(summary["maximum_magnitude"], 1)
)

col4.metric(
    "Mean depth (km)",
    format_value(summary["average_depth"])
)

st.divider()


# AUTOMATIC INSIGHTS

st.subheader("Key insights")

for insight in get_insights(filtered):

    st.markdown(f"- {insight}")

st.divider()


# REUSABLE CHART SETTINGS

def display_chart(fig):

    fig.update_layout(
        margin=dict(l=20, r=20, t=30, b=20),
        legend_title_text="",
        height=380
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# MAGNITUDE AND DEPTH DISTRIBUTIONS

left, right = st.columns(2)

with left:

    st.subheader("Magnitude distribution")

    fig = px.histogram(
        filtered,
        x="mag",
        nbins=20,
        color_discrete_sequence=["#14B8A6"],
        labels={"mag": "Magnitude"}
    )

    fig.update_yaxes(title="Number of earthquakes")

    display_chart(fig)

    st.caption(
        "Shows how frequently different earthquake "
        "magnitudes occur in the selected data."
    )


with right:

    st.subheader("Depth distribution")

    fig = px.histogram(
        filtered,
        x="depth_km",
        nbins=25,
        color_discrete_sequence=["#38BDF8"],
        labels={"depth_km": "Depth (km)"}
    )

    fig.update_yaxes(title="Number of earthquakes")

    display_chart(fig)

    st.caption(
        "Shows the distribution of earthquake depths "
        "below the Earth's surface."
    )


# EARTHQUAKE FREQUENCY

st.subheader("Earthquakes over time")

daily = get_daily_activity(filtered)

if not daily.empty:

    daily = daily.rename("Earthquakes").reset_index()

    fig = px.line(
        daily,
        x="time",
        y="Earthquakes",
        markers=True,
        color_discrete_sequence=["#14B8A6"],
        labels={"time": "Date (UTC)"}
    )

    display_chart(fig)

else:

    st.info("No valid dates available.")

st.caption(
    "Shows daily earthquake counts in the selected dataset, "
    "not the total number occurring worldwide."
)


# CATEGORY BREAKDOWN AND LOCATIONS

left, right = st.columns(2)

with left:

    st.subheader("Magnitude categories")

    categories = (
        filtered["category"]
        .value_counts()
        .rename_axis("category")
        .reset_index(name="count")
    )

    fig = px.pie(
        categories,
        names="category",
        values="count",
        color="category",
        color_discrete_map=MAGNITUDE_COLOURS,
        hole=0.55
    )

    fig.update_traces(
        textinfo="percent"
    )

    display_chart(fig)

    st.caption(
        "Shows the proportion of earthquakes "
        "within each magnitude category."
    )


with right:

    st.subheader("Most recorded locations")

    locations = (
        filtered["place"]
        .dropna()
        .value_counts()
        .head(8)
        .rename_axis("Location")
        .reset_index(name="Earthquakes")
    )

    fig = px.bar(
        locations,
        x="Earthquakes",
        y="Location",
        orientation="h",
        color_discrete_sequence=["#14B8A6"]
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    display_chart(fig)

    st.caption(
        "Counts repeated USGS location descriptions. "
        "These are not necessarily grouped by country."
    )


# RELATIONSHIP ANALYSIS

st.divider()

st.subheader("Magnitude versus depth")

fig = px.scatter(
    filtered,
    x="depth_km",
    y="mag",
    color="category",
    color_discrete_map=MAGNITUDE_COLOURS,
    hover_name="place",
    opacity=0.75,
    labels={
        "depth_km": "Depth (km)",
        "mag": "Magnitude",
        "category": "Magnitude category"
    }
)

display_chart(fig)

st.caption(
    "Each point represents an earthquake. "
    "The chart helps identify relationships, "
    "clusters and unusual observations."
)


# CORRELATION HEATMAP

st.subheader("Correlation analysis")

correlation = get_correlation(filtered)

correlation = correlation.rename(
    index={
        "mag": "Magnitude",
        "depth_km": "Depth",
        "significance": "Significance"
    },
    columns={
        "mag": "Magnitude",
        "depth_km": "Depth",
        "significance": "Significance"
    }
)

fig = px.imshow(
    correlation,
    text_auto=".2f",
    color_continuous_scale="RdBu_r",
    zmin=-1,
    zmax=1,
    aspect="auto"
)

display_chart(fig)

with st.expander("Understanding correlation"):

    st.markdown("""
    Pearson correlation measures the strength and direction
    of a linear relationship between two numerical variables.

    - **+1:** Perfect positive linear relationship.
    - **0:** No linear relationship.
    - **-1:** Perfect negative linear relationship.

    Missing correlation values may occur when there are
    insufficient observations or a variable has no variation.

    Correlation does not prove causation.
    """)


# DESCRIPTIVE STATISTICS

st.divider()

st.subheader("Descriptive statistics")

statistics = get_descriptive_statistics(filtered)

statistics = statistics.rename(
    columns={
        "mag": "Magnitude",
        "depth_km": "Depth (km)",
        "significance": "Significance"
    },
    index={
        "count": "Count",
        "mean": "Mean",
        "std": "Standard deviation",
        "min": "Minimum",
        "25%": "First quartile",
        "50%": "Median",
        "75%": "Third quartile",
        "max": "Maximum"
    }
)

st.dataframe(
    statistics,
    use_container_width=True
)

with st.expander("Understanding these statistics"):

    st.markdown("""
    **Mean:** The arithmetic average of the values.

    **Median:** The middle value of an ordered dataset.

    **Standard deviation:** Measures how spread out
    values are around their mean.

    **Minimum and maximum:** The smallest and largest values.

    **Quartiles:** Divide ordered observations into
    four approximately equal groups.
    """)


# DATA DOWNLOAD

st.download_button(
    "Download statistical summary",
    data=statistics.to_csv().encode("utf-8"),
    file_name="quakemaster_statistics.csv",
    mime="text/csv"
)


# DISCLAIMER

st.caption(
    "Source: United States Geological Survey (USGS). "
    "Analysis is based on available local records. "
    "QuakeMaster does not predict future earthquakes."
)

show_page_feedback("Dashboard")

show_footer()