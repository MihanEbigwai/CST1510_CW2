"""QuakeMaster - Interactive earthquake world map."""

import pandas as pd
import pydeck as pdk
import streamlit as st

from app_model.db import connect_database
from app_model.session import require_login

from app_model.analytics import (
    load_earthquake_data,
    get_magnitude_category,
    MAGNITUDE_COLOURS
)
from app_model.feedback import show_page_feedback
from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="World Map | QuakeMaster",
    page_icon="🌍",
    layout="wide"
)

require_login()

page_header("World Map", "Discover the geographical distribution of earthquakes.")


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


# CHECK COORDINATES

required_columns = [
    "latitude",
    "longitude",
    "mag"
]

if not all(column in df.columns
           for column in required_columns):

    st.warning(
        "Geographic coordinates are not available. "
        "Run fetch_data.py and load_data.py first."
    )

    st.stop()


total_records = len(df)

# Only plot records with valid geographical coordinates.

df = df.dropna(subset=required_columns)

df = df[
    df["latitude"].between(-90, 90)
    &
    df["longitude"].between(-180, 180)
].copy()


if df.empty:

    st.info(
        "No earthquakes with valid coordinates are available."
    )

    st.stop()


mapped_records = len(df)


# PREPARE MAP DATA

df["category"] = df["mag"].apply(
    get_magnitude_category
)


def hex_to_rgb(colour):

    colour = colour.lstrip("#")

    return [
        int(colour[0:2], 16),
        int(colour[2:4], 16),
        int(colour[4:6], 16),
        190
    ]


df["colour"] = df["category"].map(
    MAGNITUDE_COLOURS
).apply(hex_to_rgb)


# Larger magnitudes produce larger map markers.

df["radius"] = (
    df["mag"].clip(lower=0) + 1
) * 3


# MAP FILTERS

st.sidebar.header("Map filters")

filtered = df.copy()


search = st.sidebar.text_input(
    "Search location",
    placeholder="e.g. Japan"
)

if search:

    filtered = filtered[
        filtered["place"].str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )
    ]


def range_filter(data, column, label):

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


filtered = range_filter(
    filtered,
    "mag",
    "Magnitude range"
)

filtered = range_filter(
    filtered,
    "depth_km",
    "Depth range (km)"
)


# MAGNITUDE CATEGORIES

categories = list(MAGNITUDE_COLOURS.keys())

selected_categories = st.sidebar.multiselect(
    "Magnitude categories",
    options=categories,
    default=categories
)

filtered = filtered[
    filtered["category"].isin(selected_categories)
].copy()


# MAP TYPE

map_type = st.sidebar.radio(
    "Map display",
    [
        "Earthquake locations",
        "Density heatmap"
    ]
)


if filtered.empty:

    st.warning("No earthquakes match your filters.")

    st.stop()


# SUMMARY STATISTICS

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Mapped earthquakes",
    f"{len(filtered):,}"
)

col2.metric(
    "Highest magnitude",
    f"{filtered['mag'].max():.1f}"
)

col3.metric(
    "Average magnitude",
    f"{filtered['mag'].mean():.2f}"
)

depth = filtered["depth_km"].mean()

col4.metric(
    "Average depth",
    f"{depth:.1f} km" if pd.notna(depth) else "N/A"
)


if mapped_records < total_records:

    st.caption(
        f"{total_records - mapped_records} records are excluded "
        "because their coordinates or magnitudes are missing or invalid."
    )


# PREPARE TOOLTIP VALUES

filtered["date_display"] = (
    filtered["time"]
    .dt.strftime("%d %b %Y, %H:%M UTC")
    .fillna("Unknown")
)

filtered["depth_display"] = filtered["depth_km"].apply(
    lambda value: f"{value:.1f} km"
    if pd.notna(value) else "Unknown"
)

map_data = filtered[
    [
        "latitude",
        "longitude",
        "place",
        "mag",
        "colour",
        "radius",
        "date_display",
        "depth_display"
    ]
].copy()

map_data["place"] = map_data["place"].fillna(
    "Unknown location"
)


# CREATE MAP LAYER

if map_type == "Earthquake locations":

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_data,
        get_position="[longitude, latitude]",
        get_fill_color="colour",
        get_radius="radius",
        radius_units="pixels",
        radius_min_pixels=4,
        radius_max_pixels=25,
        pickable=True,
        auto_highlight=True
    )

    tooltip = {
        "text": (
            "{place}\n"
            "Magnitude: {mag}\n"
            "Depth: {depth_display}\n"
            "Date: {date_display}"
        )
    }

else:

    layer = pdk.Layer(
        "HeatmapLayer",
        data=map_data,
        get_position="[longitude, latitude]",
        radius_pixels=40
    )

    tooltip = None


# INITIAL MAP VIEW

view = pdk.ViewState(
    latitude=10,
    longitude=0,
    zoom=1,
    pitch=0
)


# DISPLAY MAP

deck = pdk.Deck(
    layers=[layer],
    initial_view_state=view,
    map_style=None,
    tooltip=tooltip
)

st.pydeck_chart(
    deck,
    height=600
)


# MAP LEGEND

if map_type == "Earthquake locations":

    st.markdown("""
    **Magnitude legend**

    🟢 Below 3.0 ·
    🟡 3.0–3.9 ·
    🟠 4.0–4.9 ·
    🔴 5.0–5.9 ·
    🟣 6.0 and above
    """)

    st.caption(
        "Larger circles represent higher earthquake magnitudes."
    )

else:

    st.info(
        "Brighter areas represent a higher concentration "
        "of recorded earthquake locations."
    )


# STRONGEST EARTHQUAKES

st.divider()

st.subheader("Strongest earthquakes in the selected area")

strongest = filtered.nlargest(5, "mag")

st.dataframe(
    strongest[
        [
            "place",
            "mag",
            "depth_km",
            "latitude",
            "longitude"
        ]
    ],

    hide_index=True,

    column_config={
        "place": "Location",
        "mag": "Magnitude",
        "depth_km": "Depth (km)",
        "latitude": "Latitude",
        "longitude": "Longitude"
    }
)


# EXPLANATION

with st.expander("Understanding the earthquake map"):

    st.markdown("""
    **Latitude:** Position north or south of the equator.

    **Longitude:** Position east or west of the prime meridian.

    **Earthquake locations:** Each circle represents
    one recorded earthquake.

    **Density heatmap:** Highlights areas containing
    many nearby earthquake observations.

    The map describes the available historical data.
    It does not predict future earthquakes or measure
    the probability of an earthquake occurring.
    """)


st.caption(
    "Data source: United States Geological Survey (USGS). "
    "Local records may include manually entered observations."
)

show_page_feedback("World Map")

show_footer()