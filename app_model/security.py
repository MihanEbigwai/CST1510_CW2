"""Two-factor authentication for QuakeMaster."""

import secrets
import time

from io import BytesIO

import bcrypt
import pyotp
import qrcode

from cryptography.fernet import Fernet

from app_model.users import get_user, is_valid_hash


# AUTHENTICATOR SETUP

def generate_secret():
    """Generate a unique authenticator secret."""

    return pyotp.random_base32()


def generate_qr_code(username, secret):
    """Create a QR code for an authenticator application."""

    uri = pyotp.TOTP(secret).provisioning_uri(
        name=username,
        issuer_name="QuakeMaster"
    )

    image = qrcode.make(uri)

    output = BytesIO()

    image.save(output, format="PNG")

    return output.getvalue()


# ENCRYPTION

def encrypt_secret(secret, key):

    cipher = Fernet(key.encode())

    return cipher.encrypt(
        secret.encode()
    ).decode()


def decrypt_secret(encrypted_secret, key):

    cipher = Fernet(key.encode())

    return cipher.decrypt(
        encrypted_secret.encode()
    ).decode()


# CHECK AUTHENTICATION STATUS

def is_2fa_enabled(conn, username):

    result = conn.execute("""
        SELECT username
        FROM two_factor
        WHERE username = ?
    """, (username,)).fetchone()

    return result is not None


# VERIFY AUTHENTICATOR CODE

def verify_setup_code(secret, code):

    code = code.strip()

    if len(code) != 6 or not code.isascii() or not code.isdigit():

        return False

    return pyotp.TOTP(secret).verify(code)


# ENABLE TWO-FACTOR AUTHENTICATION

def enable_2fa(conn, username, secret, code, key):

    if get_user(conn, username) is None:

        raise ValueError("Account not found.")

    if not verify_setup_code(secret, code):

        raise ValueError("Incorrect verification code.")

    if is_2fa_enabled(conn, username):

        raise ValueError("Two-factor authentication is already enabled.")

    encrypted = encrypt_secret(secret, key)

    # Generate eight random recovery codes.

    recovery_codes = [
        secrets.token_hex(6).upper()
        for _ in range(8)
    ]

    with conn:

        conn.execute("""
            INSERT INTO two_factor (
                username, secret, last_used_step
            )
            VALUES (?, ?, ?)
        """, (
            username,
            encrypted,
            int(time.time()) // 30
        ))

        for recovery_code in recovery_codes:

            hashed = bcrypt.hashpw(
                recovery_code.encode(),
                bcrypt.gensalt()
            ).decode()

            conn.execute("""
                INSERT INTO recovery_codes (
                    username, code_hash
                )
                VALUES (?, ?)
            """, (username, hashed))

    return recovery_codes


# VERIFY LOGIN CODE

def verify_login_code(conn, username, code, key):

    code = code.strip()

    if len(code) != 6 or not code.isascii() or not code.isdigit():

        return False

    result = conn.execute("""
        SELECT secret, last_used_step
        FROM two_factor
        WHERE username = ?
    """, (username,)).fetchone()

    if result is None:

        return False

    encrypted_secret, last_used_step = result

    secret = decrypt_secret(
        encrypted_secret,
        key
    )

    totp = pyotp.TOTP(secret)

    current_step = int(time.time()) // 30

    if current_step <= last_used_step:

        return False

    if not totp.verify(code):

        return False

    cursor = conn.execute("""
        UPDATE two_factor
        SET last_used_step = ?
        WHERE username = ?
        AND last_used_step < ?
    """, (
        current_step,
        username,
        current_step
    ))

    conn.commit()

    return cursor.rowcount == 1


# RECOVERY CODES

def use_recovery_code(conn, username, code):

    code = code.strip().upper()

    if len(code) != 12:

        return False

    rows = conn.execute("""
        SELECT id, code_hash
        FROM recovery_codes
        WHERE username = ?
    """, (username,)).fetchall()

    for code_id, code_hash in rows:

        if bcrypt.checkpw(
            code.encode(),
            code_hash.encode()
        ):

            cursor = conn.execute("""
                DELETE FROM recovery_codes
                WHERE id = ?
                AND username = ?
            """, (code_id, username))

            conn.commit()

            return cursor.rowcount == 1

    return False


# DISABLE TWO-FACTOR AUTHENTICATION

def disable_2fa(conn, username, password):

    user = get_user(conn, username)

    if user is None:

        return False

    if not is_valid_hash(password, user[2]):

        return False

    with conn:

        conn.execute("""
            DELETE FROM two_factor
            WHERE username = ?
        """, (username,))

        conn.execute("""
            DELETE FROM recovery_codes
            WHERE username = ?
        """, (username,))

    return True