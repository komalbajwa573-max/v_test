"""
DatabaseManager
---------------
Handles every SQLite query used by VisitorLens.

Table: visits
    id          INTEGER  (primary key)
    page_name   TEXT
    visitor_ip  TEXT
    visit_time  TEXT     (YYYY-MM-DD HH:MM:SS)
"""
import os
import sqlite3
import threading


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "visitorlens.db")


class DatabaseManager:

    def __init__(self, db_path=DEFAULT_DB_PATH):

        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        self.connection = sqlite3.connect(
            db_path,
            check_same_thread=False
        )

        # One lock so the API and the dashboard threads never
        # use the connection at the same moment.
        self.lock = threading.Lock()

    def _fetch_all(self, query, params=()):

        with self.lock:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()

    def _fetch_one_value(self, query, params=()):

        rows = self._fetch_all(query, params)
        return rows[0][0] if rows else 0

    def create_tables(self):

        with self.lock:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS visits(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    page_name TEXT,
                    visitor_ip TEXT,
                    visit_time TEXT
                )
            """)
            self.connection.commit()

    def add_visit(self, visit):

        with self.lock:
            self.connection.execute("""
                INSERT INTO visits(page_name, visitor_ip, visit_time)
                VALUES(?, ?, ?)
            """, (
                visit.page_name,
                visit.visitor_ip,
                visit.visit_time
            ))
            self.connection.commit()

    def get_all_visits(self):

        return self._fetch_all("SELECT * FROM visits")

    def get_total_visits(self):

        return self._fetch_one_value("SELECT COUNT(*) FROM visits")

    def get_page_visits(self, page_name):

        return self._fetch_one_value(
            "SELECT COUNT(*) FROM visits WHERE page_name = ?",
            (page_name,)
        )

    def get_unique_visitors(self):

        return self._fetch_one_value(
            "SELECT COUNT(DISTINCT visitor_ip) FROM visits"
        )

    def get_today_visits(self, today):

        # visit_time starts with the date, e.g. "2026-12-05 10:30:00"
        return self._fetch_one_value(
            "SELECT COUNT(*) FROM visits WHERE visit_time LIKE ?",
            (today + "%",)
        )

    def get_top_page(self):

        rows = self._fetch_all("""
            SELECT page_name, COUNT(*) AS total
            FROM visits
            GROUP BY page_name
            ORDER BY total DESC
            LIMIT 1
        """)
        return rows[0] if rows else None

    def get_recent_visits(self, limit=10):

        return self._fetch_all("""
            SELECT page_name, visitor_ip, visit_time
            FROM visits
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
