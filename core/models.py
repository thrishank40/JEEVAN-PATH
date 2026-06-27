import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'jeevanpath.db')

# 🔹 Core SQLite connection
def get_connection():
    return sqlite3.connect(DB_PATH)

# 🔹 Compatibility function (fixes import error)
def get_db_connection():
    return get_connection()

def initialize_database():
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS villages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                lat REAL NOT NULL,
                lng REAL NOT NULL,
                population INTEGER NOT NULL,
                severity_index REAL NOT NULL,
                growth_rate REAL NOT NULL,
                vulnerable_pct REAL NOT NULL,
                road_risk REAL NOT NULL,
                weather_risk REAL NOT NULL,
                last_visited TEXT,
                current_cases INTEGER DEFAULT 0
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS allocations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clinic_id INTEGER NOT NULL,
                village_id INTEGER NOT NULL,
                allocation_date TEXT DEFAULT CURRENT_TIMESTAMP,
                priority_score REAL,
                distance REAL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS simulations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_date TEXT DEFAULT CURRENT_TIMESTAMP,
                km_saved REAL,
                coverage_improvement REAL,
                avg_response_time_reduction REAL,
                cost_savings_inr REAL,
                haei_score REAL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

        print("SQLite database initialized successfully.")

    except Exception as e:
        print("Database initialization failed:", e)


def log_activity(username, action, details=None):
    """Insert a record into the activity log."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO activity_log (username, action, details) VALUES (?, ?, ?)",
            (username, action, details)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print("Activity log error:", e)


def get_recent_activity(limit=50):
    """Retrieve recent activity log entries."""
    try:
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM activity_log ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        print("Activity fetch error:", e)
        return []


if __name__ == '__main__':
    initialize_database()