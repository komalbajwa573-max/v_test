"""
Send the VisitorLens report from the command line.

Run:  python send_report.py
Use Windows Task Scheduler (or cron) to run it once a day for a daily
report even when the dashboard is closed.
"""
from config.settings_manager import SettingsManager
from database.db_manager import DatabaseManager
from services.remote_stats_service import RemoteStatsService
from services.report_service import ReportService
from services.stats_service import StatsService


def main():

    settings = SettingsManager()
    api_url = settings.get("api_url").strip()

    if api_url:
        stats = RemoteStatsService(api_url)
    else:
        db = DatabaseManager()
        db.create_tables()
        stats = StatsService(db)

    report = ReportService(stats, settings)

    print(report.build_report())
    print()

    report.send_report()
    print("Report sent to", settings.get("email"))


if __name__ == "__main__":
    main()
