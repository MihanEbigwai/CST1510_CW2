"""Retrieve and clean earthquake data from the USGS API."""

from pathlib import Path
import pandas as pd
import requests


URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

PARAMS = {
    "format": "geojson",
    "minmagnitude": 2.5,
    "limit": 500,
    "orderby": "time"
}

RECORDS_KEY = "features"

RENAME = {
    "id": "event_id",
    "properties_mag": "mag",
    "properties_place": "place",
    "properties_time": "time",
    "properties_magType": "mag_type",
    "properties_sig": "significance",
    "properties_tsunami": "tsunami"
}

KEEP = [
    "event_id",
    "time",
    "place",
    "mag",
    "mag_type",
    "significance",
    "depth_km",
    "tsunami",
    "latitude",
    "longitude"
]

MUST_HAVE = ["event_id", "mag"]

RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"


def get_data(url, params):
    """Retrieve earthquake data from the API."""

    try:
        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as error:
        print("Could not retrieve data:", error)
        return None


def make_table(data, records_key):
    """Convert nested JSON into a DataFrame."""

    records = data[records_key] if records_key else data

    return pd.json_normalize(records, sep="_")


def tidy_data(df):
    """Clean and organise earthquake data."""

    if df.empty:
        return pd.DataFrame(columns=KEEP)

    df = df.rename(columns=RENAME)

    # USGS coordinates are longitude, latitude and depth.
    coordinates = df["geometry_coordinates"]

    df["longitude"] = coordinates.str[0]
    df["latitude"] = coordinates.str[1]
    df["depth_km"] = coordinates.str[2]

    # Convert timestamps from milliseconds to readable UTC dates.
    df["time"] = pd.to_datetime(
        df["time"],
        unit="ms",
        utc=True,
        errors="coerce"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")

    df["mag"] = pd.to_numeric(
        df["mag"],
        errors="coerce"
    )

    df["place"] = df["place"].fillna("Unknown location")

    df = df[KEEP]

    df = df.dropna(subset=MUST_HAVE)

    df = df.drop_duplicates(subset="event_id")

    return df.reset_index(drop=True)


def save_data(df, path):
    """Save the cleaned dataset as a CSV file."""

    path.parent.mkdir(exist_ok=True)

    df.to_csv(path, index=False)

    print(f"Saved {len(df)} earthquake records to {path}")


if __name__ == "__main__":

    data = get_data(URL, PARAMS)

    if data is not None:

        table = make_table(data, RECORDS_KEY)

        table = tidy_data(table)

        if not table.empty:

            save_data(table, RAW_FILE)

            print(table.head())

        else:

            print("No earthquake records were returned.")