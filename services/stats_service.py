"""
StatsService
------------
Turns raw database rows into the numbers shown on the dashboard
and in the email report.

Both StatsService (local SQLite) and RemoteStatsService (Render API)
offer the same two methods, get_summary() and get_recent_visits(),
so the dashboard can use either one without knowing which it has.
"""
from datetime import datetime


class StatsService:

    def __init__(self, database_manager):

        self.database_manager = database_manager

    def get_total_visits(self):

        return self.database_manager.get_total_visits()

    def get_all_visits(self):

        return self.database_manager.get_all_visits()

    def get_page_visits(self, page_name):

        return self.database_manager.get_page_visits(page_name)

    def get_unique_visitors(self):

        return self.database_manager.get_unique_visitors()

    def get_today_visits(self):

        today = datetime.now().strftime("%Y-%m-%d")
        return self.database_manager.get_today_visits(today)

    def get_top_page(self):

        row = self.database_manager.get_top_page()

        if row is None:
            return {"page": None, "visits": 0}

        return {"page": row[0], "visits": row[1]}

    def get_recent_visits(self, limit=10):

        rows = self.database_manager.get_recent_visits(limit)

        return [
            {"page": page, "ip": ip, "time": time}
            for page, ip, time in rows
        ]

    def get_summary(self, pages):

        return {
            "total_visits": self.get_total_visits(),
            "unique_visitors": self.get_unique_visitors(),
            "today_visits": self.get_today_visits(),
            "pages": {
                page: self.get_page_visits(page) for page in pages
            },
            "top_page": self.get_top_page()
        }
