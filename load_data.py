"""Import earthquake data into the SQLite database."""

from pathlib import Path

from app_model.records import (
    count_records,
    load_csv,
    import_new_earthquakes,
    upgrade_record_sources
)
from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.users import migrate_users_file

from app_model.records import (
    count_records,
    load_csv,
    import_new_earthquakes
)


DATA_FOLDER = Path(__file__).parent / "DATA"


def records_table_exists(conn):

    result = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'records'
    """).fetchone()

    return result is not None


def load_earthquakes(conn):

    csv_file = DATA_FOLDER / "raw.csv"

    if not csv_file.exists():

        print("Run fetch_data.py first.")
        return

    if records_table_exists(conn):

        added = import_new_earthquakes(
            conn,
            csv_file
        )

        print(f"Imported {added} new earthquakes.")

    else:

        load_csv(conn, csv_file)

        print("Earthquake database created.")

    upgrade_record_sources(conn)

    print(f"Total records: {count_records(conn)}")


if __name__ == "__main__":

    conn = connect_database()

    try:

        create_user_table(conn)

        load_earthquakes(conn)

        moved = migrate_users_file(
            conn,
            DATA_FOLDER / "users.txt"
        )

        print(f"Imported {moved} previous users.")

    finally:

        conn.close()