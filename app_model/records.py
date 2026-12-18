"""
records.py - Week 10: your API data, stored in the 'records' table.

The table is created from raw.csv, so its columns are whatever your data has.
Each row can be found by its row_id (SQLite's built-in rowid).
"""

import math
import pandas as pd

from app_model.session import is_admin

TABLE = "records"

def load_csv(conn, csv_path):
    """Copy a CSV file into the records table (replacing what was there). Returns the number of rows."""
    df = pd.read_csv(csv_path)
    df.to_sql(TABLE, conn, if_exists="replace", index=False)
    return len(df)


def get_columns(conn):
    """The column names of the records table."""
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {TABLE} LIMIT 0")
    return [column[0] for column in cur.description]


def get_all_records(conn):
    """Every row, as a table, with a row_id column at the front."""
    return pd.read_sql(f"SELECT rowid AS row_id, * FROM {TABLE}", conn)


def count_records(conn):
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {TABLE}")
    return cur.fetchone()[0]


def _check_column(conn, column):
    """A ? can protect a value but not a column NAME, so names are checked against the real list."""
    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")


def search_records(conn, column, text):
    """Rows where a column contains some text."""
    _check_column(conn, column)
    sql = f"SELECT rowid AS row_id, * FROM {TABLE} WHERE {column} LIKE ?"
    return pd.read_sql(sql, conn, params=(f"%{text}%",))


def add_record(conn, values):
    """INSERT one row. 'values' is a dictionary {column: value}."""
    for column in values:
        _check_column(conn, column)
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    cur = conn.cursor()
    cur.execute(f"INSERT INTO {TABLE} ({names}) VALUES ({marks})", tuple(values.values()))
    conn.commit()


def update_record(conn, row_id, column, value):
    """UPDATE one value in one row. Returns how many rows changed (0 if the row_id does not exist)."""
    _check_column(conn, column)
    cur = conn.cursor()
    cur.execute(f"UPDATE {TABLE} SET {column} = ? WHERE rowid = ?", (value, row_id))
    conn.commit()
    return cur.rowcount


def delete_record(conn, row_id):
    """DELETE one row. Returns how many rows were deleted."""
    cur = conn.cursor()
    cur.execute(f"DELETE FROM {TABLE} WHERE rowid = ?", (row_id,))
    conn.commit()
    return cur.rowcount

def upgrade_records_table(conn):
    """Add geographic columns without deleting existing records."""

    columns = get_columns(conn)

    new_columns = {
        "event_id": "TEXT",
        "latitude": "REAL",
        "longitude": "REAL"
    }

    for column, data_type in new_columns.items():

        if column not in columns:

            conn.execute(
                f"ALTER TABLE records "
                f"ADD COLUMN {column} {data_type}"
            )

    conn.commit()


def import_new_earthquakes(conn, csv_path):
    """Import new USGS earthquakes without overwriting existing records."""

    upgrade_records_table(conn)

    df = pd.read_csv(csv_path)

    if "event_id" not in df.columns:
        return 0

    df = df.dropna(subset=["event_id"])
    df = df.drop_duplicates(subset="event_id")

    existing = conn.execute("""
        SELECT event_id
        FROM records
        WHERE event_id IS NOT NULL
    """).fetchall()

    existing_ids = {row[0] for row in existing}

    # Also compare original observations that have no USGS ID.
    previous_records = conn.execute("""
        SELECT time, place, mag, depth_km
        FROM records
        WHERE event_id IS NULL
    """).fetchall()

    previous_records = set(previous_records)

    df = df[~df["event_id"].isin(existing_ids)]

    new_records = []

    for _, row in df.iterrows():

        original = (
            row["time"],
            row["place"],
            row["mag"],
            row["depth_km"]
        )

        if original not in previous_records:
            new_records.append(row.to_dict())

    if not new_records:
        return 0

    new_data = pd.DataFrame(new_records)

    columns = get_columns(conn)

    new_data = new_data[
        [column for column in new_data.columns
         if column in columns]
    ]

    new_data.to_sql(
        "records",
        conn,
        if_exists="append",
        index=False
    )

    return len(new_data)

# RECORD SOURCE TRACKING

def upgrade_record_sources(conn):
    """Add a source column to existing earthquake records."""

    upgrade_records_table(conn)

    if "source" not in get_columns(conn):

        conn.execute("""
            ALTER TABLE records
            ADD COLUMN source TEXT DEFAULT 'Unknown'
        """)

    conn.execute("""
        UPDATE records
        SET source = 'USGS'
        WHERE event_id IS NOT NULL
        AND (source IS NULL OR source = 'Unknown')
    """)

    conn.commit()


# INPUT VALIDATION

def validate_record(values):
    """Check earthquake values before saving them."""

    values = values.copy()

    place = values.get("place")

    if not isinstance(place, str) or not place.strip():
        raise ValueError("Location cannot be empty.")

    values["place"] = place.strip()

    limits = {
        "mag": (-2, 10),
        "depth_km": (-10, 800),
        "latitude": (-90, 90),
        "longitude": (-180, 180)
    }

    for column, (minimum, maximum) in limits.items():

        try:

            number = float(values[column])

        except (ValueError, TypeError, KeyError):

            raise ValueError(
                f"{column} must contain a valid number."
            )

        if not math.isfinite(number):

            raise ValueError(
                f"{column} must contain a finite number."
            )

        if not minimum <= number <= maximum:

            raise ValueError(
                f"{column} must be between "
                f"{minimum} and {maximum}."
            )

        values[column] = number

    date = pd.to_datetime(
        values.get("time"),
        errors="coerce",
        utc=True
    )

    if pd.isna(date):

        raise ValueError("Enter a valid date and time.")

    values["time"] = date.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return values


# PERMISSIONS

def check_record_permission(conn, username):

    if not is_admin(conn, username):

        raise PermissionError(
            "Only administrators can manage records."
        )


# CREATE

def create_earthquake(conn, username, values):
    """Create a manually entered earthquake."""

    check_record_permission(conn, username)

    values = validate_record(values)

    conn.execute("""
        INSERT INTO records (
            place,
            mag,
            depth_km,
            latitude,
            longitude,
            time,
            source
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        values["place"],
        values["mag"],
        values["depth_km"],
        values["latitude"],
        values["longitude"],
        values["time"],
        "Manual"
    ))

    conn.commit()


# UPDATE

def edit_earthquake(conn, username, row_id, values):
    """Update an earthquake and mark it as modified."""

    check_record_permission(conn, username)

    values = validate_record(values)

    cursor = conn.execute("""
        UPDATE records
        SET place = ?,
            mag = ?,
            depth_km = ?,
            latitude = ?,
            longitude = ?,
            time = ?,
            source = ?
        WHERE rowid = ?
    """, (
        values["place"],
        values["mag"],
        values["depth_km"],
        values["latitude"],
        values["longitude"],
        values["time"],
        "Modified",
        int(row_id)
    ))

    conn.commit()

    return cursor.rowcount


# DELETE

def remove_earthquake(conn, username, row_id):
    """Delete an earthquake after checking permissions."""

    check_record_permission(conn, username)

    return delete_record(conn, row_id)