"""Saving and loading with SQLite: a full SQL database stored in a single file.

Two tables: users (one row per account) and books (one row per book, linked to its
owner by user_id).
"""

import json
import sqlite3
from pathlib import Path

from library import Book, Library

# COLLATE NOCASE makes usernames case-insensitive, so "Alex" and "alex" can't both exist.
# Passwords are never stored: only a salt and a hash (see accounts.py).
CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    reading_goal  INTEGER,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

# user_id REFERENCES users(id) is a foreign key: every book belongs to an account.
# UNIQUE (user_id, ol_key) means each person can add a book once, but two people can
# both have it. Open Library's ID is "ol_key" because KEY is a reserved word in SQL.
CREATE_BOOKS = """
CREATE TABLE IF NOT EXISTS books (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id),
    title       TEXT NOT NULL,
    author      TEXT NOT NULL,
    genre       TEXT,
    pages       INTEGER,
    status      TEXT NOT NULL,
    rating      REAL,
    review      TEXT,
    image       TEXT,
    bio         TEXT,
    ol_key      TEXT,
    finished_on TEXT,
    UNIQUE (user_id, ol_key)
)
"""

BOOK_COLUMNS = ["title", "author", "genre", "pages", "status", "rating", "review", "image", "bio", "ol_key", "finished_on"]

# The ? marks are placeholders: sqlite3 fills them in safely, so a title like
# "Robert O'Brien" (or anything typed by a user) can never break or change the SQL.
INSERT_BOOK = f"""
INSERT INTO books (user_id, {", ".join(BOOK_COLUMNS)})
VALUES (?, {", ".join("?" for _ in BOOK_COLUMNS)})
"""

# "user_id IS ?" (rather than "=") also matches NULL: books saved before accounts existed
SELECT_BOOKS = "SELECT * FROM books WHERE user_id IS ? ORDER BY id"  # id order = order added


def backup_broken_file(path):
    """Rename a damaged file to broken_<name>, or broken_1_<name> etc. if that's taken."""
    backup = path.with_name("broken_" + path.name)
    counter = 1
    while backup.exists():
        backup = path.with_name(f"broken_{counter}_{path.name}")
        counter += 1
    path.rename(backup)


def upgrade_books_table(connection):
    """Bring a books table from an earlier version of the app up to date, keeping every row."""
    columns = [row["name"] for row in connection.execute("PRAGMA table_info(books)")]
    if "user_id" in columns and "finished_on" in columns:
        return
    # SQLite can't change an existing table's constraints, so build the new table,
    # copy the rows across, and swap them over: all in one transaction
    shared = [c for c in columns if c in BOOK_COLUMNS]
    with connection:
        connection.execute("ALTER TABLE books RENAME TO books_old")
        connection.execute(CREATE_BOOKS)
        connection.execute(
            f"INSERT INTO books ({', '.join(shared)}) SELECT {', '.join(shared)} FROM books_old ORDER BY id"
        )
        connection.execute("DROP TABLE books_old")


def import_old_json(connection, path):
    """First run after switching to SQLite: copy the books over from the old storage.json,
    then rename that file so it's kept as a backup but never imported a second time."""
    old_json = path.with_name("storage.json")
    if not old_json.exists():
        return
    with open(old_json, "r", encoding="utf-8") as f:
        books = [dict_to_book(item) for item in json.load(f)]
    with connection:
        connection.executemany(INSERT_BOOK, [book_row(book, None) for book in books])
    old_json.rename(path.with_name("storage_before_sqlite.json"))


def connect(path):
    is_new = not path.exists()
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row  # lets each row be read by column name, like a dictionary
    connection.execute("PRAGMA foreign_keys = ON")  # SQLite only enforces foreign keys when asked
    connection.execute(CREATE_USERS)
    connection.execute(CREATE_BOOKS)
    upgrade_books_table(connection)
    if is_new:
        import_old_json(connection, path)
    return connection


def open_database(filename):
    """Open the database, creating or upgrading the tables as needed.

    If the file is damaged or isn't a database, it's kept as a backup and a fresh one is started.
    """
    path = Path(filename)
    try:
        return connect(path)
    except sqlite3.DatabaseError:
        backup_broken_file(path)
        return connect(path)


def book_row(book, user_id):
    """The values for one row of the books table, in INSERT_BOOK's order."""
    data = book.to_dict()
    data["ol_key"] = data["key"]
    return (user_id, *[data[column] for column in BOOK_COLUMNS])


def save_library(library, filename, user_id=None):
    """Save one person's books: clear their rows, then insert each book, in library order."""
    connection = open_database(filename)
    try:
        with connection:  # one transaction: either every change is saved, or none are
            connection.execute("DELETE FROM books WHERE user_id IS ?", (user_id,))
            connection.executemany(INSERT_BOOK, [book_row(book, user_id) for book in library.books])
    finally:
        connection.close()


def dict_to_book(data):
    """Rebuild a Book, restoring its status before its rating."""
    new_book = Book(
        data["title"],
        data["author"],
        data["genre"],
        data["pages"],
        image=data.get("image"),
        status=data["status"],
        bio=data.get("bio"),
        key=data.get("key"),  # books saved before Phase 5 have no key
    )

    if data["rating"] is not None:
        new_book.set_rating(data["rating"])

    if data["review"] is not None:
        new_book.write_review(data["review"])

    # Creating a "read" book stamps today's date, so put back the date it was really finished
    new_book.finished_on = data.get("finished_on")

    return new_book


def load_library(filename, user_id=None):
    """Load one person's books from the database."""
    connection = open_database(filename)
    try:
        rows = connection.execute(SELECT_BOOKS, (user_id,)).fetchall()
    finally:
        connection.close()

    books = []
    for row in rows:
        data = dict(row)
        data["key"] = data.pop("ol_key")
        books.append(dict_to_book(data))
    return Library(books)
