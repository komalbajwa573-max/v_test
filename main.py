"""
VisitorLens desktop dashboard.

Run:  python main.py
"""
from config.settings_manager import SettingsManager
from database.db_manager import DatabaseManager
from ui.dashboard import Dashboard


def main():

    db = DatabaseManager()
    db.create_tables()

    settings = SettingsManager()

    dashboard = Dashboard(db, settings)
    dashboard.start()


if __name__ == "__main__":
    main()
