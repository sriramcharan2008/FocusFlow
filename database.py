import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "focusflow.db")


def get_connection():
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            task TEXT,
            planned_minutes INTEGER NOT NULL,
            completed_minutes INTEGER DEFAULT 0,
            distraction_seconds INTEGER DEFAULT 0,
            finished INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS app_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            app_name TEXT NOT NULL,
            seconds INTEGER NOT NULL,
            is_distraction INTEGER DEFAULT 0,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS momentum_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            score REAL NOT NULL,
            reason TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS blocked_apps (
            app_name TEXT PRIMARY KEY
        )
    """)

    conn.commit()
    conn.close()



def create_session(date, task, planned_minutes):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (date, task, planned_minutes) VALUES (?, ?, ?)",
        (date, task, planned_minutes),
    )
    session_id = cur.lastrowid
    conn.commit()
    conn.close()
    return session_id


def finish_session(session_id, completed_minutes, distraction_seconds):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE sessions
           SET completed_minutes = ?, distraction_seconds = ?, finished = 1
           WHERE id = ?""",
        (completed_minutes, distraction_seconds, session_id),
    )
    conn.commit()
    conn.close()


def get_sessions_between(start_date, end_date):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM sessions WHERE date BETWEEN ? AND ? ORDER BY date",
        (start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_sessions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sessions ORDER BY date")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]



def log_app_usage(session_id, app_name, seconds, is_distraction):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO app_usage (session_id, app_name, seconds, is_distraction) VALUES (?, ?, ?, ?)",
        (session_id, app_name, seconds, int(is_distraction)),
    )
    conn.commit()
    conn.close()


def get_app_usage_for_session(session_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM app_usage WHERE session_id = ?", (session_id,))
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_top_apps(limit=10):
   
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT app_name, SUM(seconds) as total_seconds, MAX(is_distraction) as is_distraction
           FROM app_usage GROUP BY app_name ORDER BY total_seconds DESC LIMIT ?""",
        (limit,),
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]




def save_momentum(date, score, reason):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO momentum_history (date, score, reason) VALUES (?, ?, ?)",
        (date, score, reason),
    )
    conn.commit()
    conn.close()


def get_recent_momentum(limit=14):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM momentum_history ORDER BY date DESC LIMIT ?", (limit,)
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in reversed(rows)]




def set_setting(key, value):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


def get_setting(key, default=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return row["value"] if row else default




def add_blocked_app(app_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO blocked_apps (app_name) VALUES (?)", (app_name,))
    conn.commit()
    conn.close()


def remove_blocked_app(app_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM blocked_apps WHERE app_name = ?", (app_name,))
    conn.commit()
    conn.close()


def get_blocked_apps():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT app_name FROM blocked_apps")
    rows = cur.fetchall()
    conn.close()
    return [row["app_name"] for row in rows]
