"""Create the application's database tables."""


def create_user_table(conn):
    # Store registered users.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    """)

    # Store failed login attempts and lockout times.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS login_attempts (
            username TEXT PRIMARY KEY COLLATE NOCASE,
            attempts INTEGER DEFAULT 0,
            locked_until REAL DEFAULT 0
        )
    """)

    conn.commit()

def upgrade_user_table(conn):
    """Add profile information without deleting existing users."""

    columns = conn.execute(
        "PRAGMA table_info(users)"
    ).fetchall()

    existing_columns = [column[1] for column in columns]

    new_columns = {
        "profile_picture": "BLOB",
        "created_at": "TEXT"
    }

    for column, data_type in new_columns.items():

        if column not in existing_columns:

            conn.execute(
                f"ALTER TABLE users "
                f"ADD COLUMN {column} {data_type}"
            )

    conn.commit()

def create_chat_table(conn):
    """Store AI conversations and answer feedback."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            chart TEXT,
            feedback INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()

def create_feedback_table(conn):
    """Store user ratings for application pages."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS page_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            page TEXT NOT NULL,
            rating INTEGER NOT NULL
                CHECK(rating BETWEEN 1 AND 5),
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(username, page)
        )
    """)

    conn.commit()

def create_security_tables(conn):
    """Create tables for two-factor authentication."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS two_factor (
            username TEXT PRIMARY KEY,
            secret TEXT NOT NULL,
            last_used_step INTEGER DEFAULT -1
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS recovery_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            code_hash TEXT NOT NULL
        )
    """)

    conn.commit()