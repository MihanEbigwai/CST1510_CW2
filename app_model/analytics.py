"""Reusable earthquake data analysis functions."""

import pandas as pd

from app_model.records import get_all_records


def load_earthquake_data(conn):
    """Retrieve earthquake data and prepare it for analysis."""

    df = get_all_records(conn)

    numerical_columns = [
        "mag",
        "depth_km",
        "significance",
        "latitude",
        "longitude"
    ]

    for column in numerical_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    df["time"] = pd.to_datetime(
        df["time"],
        errors="coerce",
        utc=True
    )

    return df


def get_summary(df):
    """Calculate the main earthquake statistics."""

    return {
        "total": len(df),

        "average_magnitude": df["mag"].mean(),

        "maximum_magnitude": df["mag"].max(),

        "average_depth": df["depth_km"].mean(),

        "latest": df["time"].max(),

        "earliest": df["time"].min(),

        "missing_values": int(df.isna().sum().sum())
    }


def get_recent_earthquakes(df, limit=5):
    """Return the most recent earthquake records."""

    return df.sort_values(
        "time",
        ascending=False
    ).head(limit)


def get_magnitude_category(magnitude):
    """Group earthquake magnitudes for visualisation."""

    if pd.isna(magnitude):
        return "Unknown"

    if magnitude < 3:
        return "Below 3.0"

    elif magnitude < 4:
        return "3.0 - 3.9"

    elif magnitude < 5:
        return "4.0 - 4.9"

    elif magnitude < 6:
        return "5.0 - 5.9"

    else:
        return "6.0 and above"


def get_daily_activity(df):
    """Calculate the number of earthquakes recorded each day."""

    daily = (
        df.dropna(subset=["time"])
        .set_index("time")
        .resample("D")
        .size()
    )

    return daily

def magnitude_colour(magnitude):
    """Return a colour based on earthquake magnitude."""

    if pd.isna(magnitude):
        return ""

    if magnitude < 3:
        colour = "#22C55E"

    elif magnitude < 4:
        colour = "#EAB308"

    elif magnitude < 5:
        colour = "#F97316"

    elif magnitude < 6:
        colour = "#EF4444"

    else:
        colour = "#A855F7"

    return f"color: {colour}; font-weight: bold;"


def get_data_quality(df):
    """Summarise missing values and potential duplicate records."""

    columns = [
        column for column in df.columns
        if column != "row_id"
    ]

    data = df[columns]

    return {
        "total_records": len(data),

        "missing_values": int(data.isna().sum().sum()),

        "duplicates": int(data.duplicated().sum()),

        "complete_records": int(
            data.notna().all(axis=1).sum()
        )
    }

# SHARED CHART COLOURS

MAGNITUDE_COLOURS = {
    "Below 3.0": "#22C55E",
    "3.0 - 3.9": "#EAB308",
    "4.0 - 4.9": "#F97316",
    "5.0 - 5.9": "#EF4444",
    "6.0 and above": "#A855F7",
    "Unknown": "#94A3B8"
}


def get_descriptive_statistics(df):
    """Calculate descriptive statistics for numerical variables."""

    columns = ["mag", "depth_km", "significance"]

    return df[columns].describe().round(2)


def get_correlation(df):
    """Calculate correlations between numerical variables."""

    columns = ["mag", "depth_km", "significance"]

    return df[columns].corr().round(2)


def get_insights(df):
    """Generate observations using the actual dataset."""

    insights = []

    magnitudes = df["mag"].dropna()

    if not magnitudes.empty:

        percentage = (magnitudes < 4).mean() * 100

        insights.append(
            f"{percentage:.1f}% of records with known magnitudes "
            "have a magnitude below 4.0."
        )

        insights.append(
            f"The average recorded magnitude is "
            f"{magnitudes.mean():.2f}."
        )

        strongest = df.loc[magnitudes.idxmax()]

        insights.append(
            f"The strongest recorded earthquake had a "
            f"magnitude of {strongest['mag']:.1f} "
            f"at {strongest['place']}."
        )

    depths = df["depth_km"].dropna()

    if not depths.empty:

        insights.append(
            f"The average recorded earthquake depth is "
            f"{depths.mean():.1f} km."
        )

    correlation = df["mag"].corr(df["depth_km"])

    if pd.notna(correlation):

        insights.append(
            f"The correlation between magnitude and depth "
            f"is {correlation:.2f}."
        )

    return insights