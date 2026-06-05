import sqlite3
import json

DB_NAME = "skladchina.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            user_id INTEGER PRIMARY KEY,
            data TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def save_session(user_id, session_data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO sessions(user_id, data)
        VALUES (?, ?)
    """, (
        user_id,
        json.dumps(session_data)
    ))

    conn.commit()
    conn.close()


def load_session(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT data
        FROM sessions
        WHERE user_id = ?
    """, (user_id,))

    row = cursor.fetchone()

    conn.close()

    if not row:
        return None

    return json.loads(row[0])


def delete_session(user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM sessions
        WHERE user_id = ?
    """, (user_id,))

    conn.commit()
    conn.close()
