"""Reusable interface components for QuakeMaster."""

from pathlib import Path

import streamlit as st


LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"


def show_brand():
    """Display the QuakeMaster logo."""

    if LOGO.exists():
        st.logo(str(LOGO))


def page_header(title, description):
    """Display a consistent page heading."""

    st.title(title)
    st.caption(description)
    st.divider()


def show_footer():
    """Display application and data source information."""

    st.divider()

    st.caption(
        "QuakeMaster | CST1510 Coursework"
    )

    st.caption(
        "Earthquake data provided by the "
        "United States Geological Survey (USGS)."
    )


def display_chart(figure, height=380):
    """Apply consistent styling to Plotly charts."""

    figure.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=30, b=20),
        legend_title_text=""
    )

    st.plotly_chart(
        figure,
        use_container_width=True
    )