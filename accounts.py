"""Accounts: creating them, signing in, changing passwords, reading goals, and deleting.

Passwords are never stored. Each account gets a random "salt", and only a hash of
salt + password is saved. A hash can't be turned back into the password; signing in
works by hashing what was typed the same way and comparing the results.
"""

import hashlib
import hmac
import secrets
import sqlite3

from storage import open_database

# PBKDF2 repeats the hash many times on purpose: fast for one sign-in, but very slow
# for anyone trying millions of guesses against a stolen database
HASH_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 8


class AccountError(Exception):
    """Raised when an account action can't be done. The message is safe to show the user."""


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), HASH_ITERATIONS).hex()


def check_new_password(password):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AccountError(f"Passwords need at least {MIN_PASSWORD_LENGTH} characters.")


def create_account(filename, username, password):
    """Create an account and return its (user_id, username)."""
    username = username.strip()
    if len(username) < 3:
        raise AccountError("Usernames need at least 3 characters.")
    check_new_password(password)

    salt = secrets.token_hex(16)  # 16 random bytes, different for every account
    connection = open_database(filename)
    try:
        with connection:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                (username, hash_password(password, salt), salt),
            )
            user_id = cursor.lastrowid
            # Books saved before accounts existed have no owner: the first account gets them
            connection.execute("UPDATE books SET user_id = ? WHERE user_id IS NULL", (user_id,))
    except sqlite3.IntegrityError:  # the UNIQUE username rule
        raise AccountError("That username is already taken.")
    finally:
        connection.close()
    return user_id, username


def sign_in(filename, username, password):
    """Return (user_id, username) if the username and password match, otherwise None."""
    connection = open_database(filename)
    try:
        user = connection.execute(
            "SELECT id, username, password_hash, salt FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
    finally:
        connection.close()
    if user is None:
        return None
    # compare_digest takes the same time however much of the hash matches, so timing gives nothing away
    if hmac.compare_digest(hash_password(password, user["salt"]), user["password_hash"]):
        return user["id"], user["username"]
    return None


def change_password(filename, user_id, current_password, new_password):
    connection = open_database(filename)
    try:
        user = connection.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        connection.close()
    if user is None or sign_in(filename, user["username"], current_password) is None:
        raise AccountError("Your current password isn't right.")
    check_new_password(new_password)

    salt = secrets.token_hex(16)
    connection = open_database(filename)
    try:
        with connection:
            connection.execute(
                "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
                (hash_password(new_password, salt), salt, user_id),
            )
    finally:
        connection.close()


def get_reading_goal(filename, user_id):
    connection = open_database(filename)
    try:
        row = connection.execute("SELECT reading_goal FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        connection.close()
    return row["reading_goal"] if row else None


def set_reading_goal(filename, user_id, goal):
    """Save a yearly goal (a number of books), or None for no goal."""
    connection = open_database(filename)
    try:
        with connection:
            connection.execute("UPDATE users SET reading_goal = ? WHERE id = ?", (goal, user_id))
    finally:
        connection.close()


def delete_account(filename, user_id):
    """Permanently delete an account and all of its books."""
    connection = open_database(filename)
    try:
        with connection:  # both deletes happen, or neither does
            connection.execute("DELETE FROM books WHERE user_id = ?", (user_id,))
            connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
    finally:
        connection.close()
