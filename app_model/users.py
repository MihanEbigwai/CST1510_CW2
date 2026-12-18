"""User management, password security and authentication."""

import sqlite3
import time
import bcrypt

from datetime import datetime, timezone
from io import BytesIO

from PIL import Image

from app_model.schema import upgrade_user_table


MAX_ATTEMPTS = 5
LOCKOUT_SECONDS = 300


# PASSWORD SECURITY

def generate_hash(password):
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def is_valid_hash(password, hashed):
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed.encode("utf-8")
        )
    except ValueError:
        return False


def password_requirements(password):
    return {
        "At least 8 characters": len(password) >= 8,
        "An uppercase letter": any(c.isupper() for c in password),
        "A lowercase letter": any(c.islower() for c in password),
        "A number": any(c.isdigit() for c in password),
        "A special character": any(
            not c.isalnum() and not c.isspace()
            for c in password
        )
    }


def valid_password(password):
    return (
        all(password_requirements(password).values())
        and len(password.encode("utf-8")) <= 72
    )


# USER DATABASE OPERATIONS

def add_user(conn, username, password_hash, role="user"):

    upgrade_user_table(conn)

    created_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    conn.execute(
        """
        INSERT INTO users (
            username,
            password_hash,
            role,
            created_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (username, password_hash, role, created_at)
    )

    conn.commit()


def get_user(conn, username):
    return conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()


def get_all_users(conn):
    return conn.execute(
        "SELECT * FROM users"
    ).fetchall()


def update_role(conn, username, new_role):
    conn.execute(
        "UPDATE users SET role = ? WHERE username = ?",
        (new_role, username)
    )
    conn.commit()


def delete_user(conn, username):
    conn.execute(
        "DELETE FROM users WHERE username = ?",
        (username,)
    )
    conn.commit()


# REGISTRATION

def register_user(conn, username, password):
    username = username.strip()

    if not username:
        return False, "Username cannot be empty."

    if not valid_password(password):
        return False, "Password does not meet the requirements."

    try:
        add_user(conn, username, generate_hash(password))

    except sqlite3.IntegrityError:
        return False, "That username is already taken."

    return True, "Account created successfully. You can now log in."


# LOGIN SECURITY

def clear_attempts(conn, username):
    conn.execute(
        "DELETE FROM login_attempts WHERE username = ?",
        (username,)
    )
    conn.commit()


def login_user(conn, username, password):
    username = username.strip()
    user = get_user(conn, username)

    if user is None:
        return False, "Wrong username or password."

    username = user[1]
    now = time.time()

    # Read the user's previous failed attempts.
    result = conn.execute(
        """
        SELECT attempts, locked_until
        FROM login_attempts
        WHERE username = ?
        """,
        (username,)
    ).fetchone()

    attempts, locked_until = result or (0, 0)

    # Prevent login during an active lockout.
    if locked_until > now:
        remaining = int(locked_until - now) + 1

        return False, f"Account temporarily locked. Try again in {remaining} seconds."

    # Reset attempts after the lockout expires.
    if locked_until:
        attempts = 0

    # Successful login.
    if is_valid_hash(password, user[2]):
        clear_attempts(conn, username)
        return True, "Welcome back!"

    # Unsuccessful login.
    attempts += 1

    locked_until = (
        now + LOCKOUT_SECONDS
        if attempts >= MAX_ATTEMPTS
        else 0
    )

    conn.execute(
        """
        INSERT INTO login_attempts
            (username, attempts, locked_until)
        VALUES (?, ?, ?)

        ON CONFLICT(username) DO UPDATE SET
            attempts = excluded.attempts,
            locked_until = excluded.locked_until
        """,
        (username, attempts, locked_until)
    )

    conn.commit()

    if attempts >= MAX_ATTEMPTS:
        return False, "Too many failed attempts. Account locked for 5 minutes."

    return False, "Wrong username or password."


# CHANGE PASSWORD

def change_password(conn, username, current_password, new_password):
    user = get_user(conn, username)

    if user is None:
        return False, "User not found."

    if not is_valid_hash(current_password, user[2]):
        return False, "Current password is incorrect."

    if not valid_password(new_password):
        return False, "New password does not meet the requirements."

    if current_password == new_password:
        return False, "Choose a different password."

    conn.execute(
        """
        UPDATE users
        SET password_hash = ?
        WHERE username = ?
        """,
        (generate_hash(new_password), username)
    )

    conn.commit()

    return True, "Password changed successfully."


# IMPORT PREVIOUS USERS

def migrate_users_file(conn, path):
    if not path.exists():
        return 0

    added = 0

    with open(path, "r") as file:
        for line in file:
            name, password_hash = line.strip().split(",", 1)

            if get_user(conn, name) is None:
                add_user(conn, name, password_hash)
                added += 1

    return added

# PROFILE MANAGEMENT

def get_profile(conn, username):
    """Retrieve account information without password hashes."""

    return conn.execute(
        """
        SELECT username, role, profile_picture, created_at
        FROM users
        WHERE username = ?
        """,
        (username,)
    ).fetchone()


def save_profile_picture(conn, username, image_data):
    """Validate, resize and save a profile picture."""

    if len(image_data) > 2 * 1024 * 1024:
        raise ValueError("Image must be smaller than 2 MB.")

    try:

        with Image.open(BytesIO(image_data)) as image:

            if image.format not in ("JPEG", "PNG"):
                raise ValueError("Use a JPG or PNG image.")

            if image.width * image.height > 20_000_000:
                raise ValueError("Image dimensions are too large.")

            image.thumbnail((400, 400))

            image = image.convert("RGB")

            output = BytesIO()

            image.save(output, format="JPEG", quality=85)

            picture = output.getvalue()

    except Exception as error:

        raise ValueError(
            "Please upload a valid JPG or PNG image."
        ) from error

    conn.execute(
        """
        UPDATE users
        SET profile_picture = ?
        WHERE username = ?
        """,
        (picture, username)
    )

    conn.commit()


def remove_profile_picture(conn, username):

    conn.execute(
        """
        UPDATE users
        SET profile_picture = NULL
        WHERE username = ?
        """,
        (username,)
    )

    conn.commit()


# ADMINISTRATOR MANAGEMENT

def check_admin_permission(conn, username):

    user = conn.execute(
        "SELECT role FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    if user is None or user[0] != "admin":

        raise PermissionError(
            "Administrator permissions required."
        )


def list_user_profiles(conn, admin_username):

    check_admin_permission(conn, admin_username)

    return conn.execute("""
        SELECT username, role, created_at
        FROM users
        ORDER BY username
    """).fetchall()


def change_user_role(conn, admin_username, username, role):

    check_admin_permission(conn, admin_username)

    if admin_username == username:

        raise ValueError(
            "You cannot change your own role."
        )

    if role not in ("user", "admin"):

        raise ValueError("Invalid account role.")

    cursor = conn.execute(
        """
        UPDATE users
        SET role = ?
        WHERE username = ?
        """,
        (role, username)
    )

    conn.commit()

    return cursor.rowcount


def admin_delete_user(conn, admin_username, username):

    check_admin_permission(conn, admin_username)

    # Retrieve the actual account name.
    user = get_user(conn, username)

    if user is None:
        return 0

    username = user[1]

    if admin_username == username:

        raise ValueError(
            "You cannot delete your own account here."
        )

    related_tables = [
    "login_attempts",
    "chat_history",
    "page_feedback",
    "two_factor",
    "recovery_codes"
]

    with conn:

        for table in related_tables:

            exists = conn.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                AND name = ?
            """, (table,)).fetchone()

            if exists:

                conn.execute(
                    f"DELETE FROM {table} WHERE username = ?",
                    (username,)
                )

        cursor = conn.execute(
            "DELETE FROM users WHERE username = ?",
            (username,)
        )

    return cursor.rowcount