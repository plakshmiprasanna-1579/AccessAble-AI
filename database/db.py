"""SQLite persistence for AccessAble AI.

The schema migration is additive: existing users and scan records are kept.
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("ACCESSABLE_DB_PATH", str(PROJECT_ROOT / "database" / "accessable.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def connection_scope():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_table():
    with connection_scope() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website_url TEXT NOT NULL,
                total_issues INTEGER DEFAULT 0,
                accessibility_score REAL DEFAULT 0,
                scan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row[1] for row in connection.execute(
                "PRAGMA table_info(scan_history)"
            ).fetchall()
        }
        if "user_id" not in columns:
            connection.execute(
                "ALTER TABLE scan_history ADD COLUMN user_id INTEGER REFERENCES users(id)"
            )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_scan_user_date "
            "ON scan_history(user_id, scan_date DESC, id DESC)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_scan_user_url "
            "ON scan_history(user_id, website_url)"
        )


def register_user(name, email, password):
    try:
        with connection_scope() as connection:
            connection.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name.strip(), email.strip().lower(), generate_password_hash(password))
            )
        return {"success": True, "message": "Registration successful."}
    except sqlite3.IntegrityError:
        return {"success": False, "message": "Email already registered."}


def verify_user(email, password):
    with connection_scope() as connection:
        user = connection.execute(
            "SELECT id, name, email, password FROM users WHERE email = ?",
            (email.strip().lower(),)
        ).fetchone()

    if user and check_password_hash(user["password"], password):
        return {"id": user["id"], "name": user["name"], "email": user["email"]}
    return None


def get_user(user_id):
    with connection_scope() as connection:
        user = connection.execute(
            "SELECT id, name, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    return dict(user) if user else None


def save_scan(website_url, total_issues, accessibility_score, user_id=None):
    with connection_scope() as connection:
        cursor = connection.execute("""
            INSERT INTO scan_history
                (website_url, total_issues, accessibility_score, user_id)
            VALUES (?, ?, ?, ?)
        """, (website_url, int(total_issues), float(accessibility_score), user_id))
        return cursor.lastrowid


def get_scan_history(user_id=None, limit=50):
    limit = max(1, min(int(limit), 100))
    with connection_scope() as connection:
        if user_id is None:
            rows = connection.execute("""
                SELECT id, website_url, total_issues, accessibility_score,
                       scan_date, user_id
                FROM scan_history
                WHERE user_id IS NULL
                ORDER BY scan_date DESC, id DESC LIMIT ?
            """, (limit,)).fetchall()
        else:
            rows = connection.execute("""
                SELECT id, website_url, total_issues, accessibility_score,
                       scan_date, user_id
                FROM scan_history
                WHERE user_id = ?
                ORDER BY scan_date DESC, id DESC LIMIT ?
            """, (user_id, limit)).fetchall()
    return [dict(row) for row in rows]


def get_scan_comparison(website_url, user_id=None):
    with connection_scope() as connection:
        records = connection.execute("""
            SELECT id, website_url, total_issues, accessibility_score,
                   scan_date, user_id
            FROM scan_history
            WHERE website_url = ? AND user_id = ?
            ORDER BY scan_date DESC, id DESC
            LIMIT 2
        """, (website_url, user_id)).fetchall()

    records = [dict(row) for row in records]
    if len(records) < 2:
        return {
            "success": False,
            "message": "At least two scans of this website are required for comparison."
        }

    latest, previous = records[0], records[1]
    score_difference = round(
        float(latest["accessibility_score"] or 0)
        - float(previous["accessibility_score"] or 0), 2
    )
    issue_difference = int(previous["total_issues"] or 0) - int(latest["total_issues"] or 0)

    return {
        "success": True,
        "website_url": website_url,
        "latest_scan": latest,
        "previous_scan": previous,
        "score_difference": score_difference,
        "issue_difference": issue_difference,
        "score_status": "Improved" if score_difference > 0 else "Declined" if score_difference < 0 else "No Change",
        "issue_status": "Improved" if issue_difference > 0 else "Increased" if issue_difference < 0 else "No Change"
    }


create_table()
