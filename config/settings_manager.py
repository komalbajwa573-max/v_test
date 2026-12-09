"""
SettingsManager
---------------
Loads and saves user settings in settings.json (project root),
so they are kept after the dashboard is closed.

The API URL default comes from the .env file (VISITORLENS_API_URL).
A value saved from the Settings tab takes priority over it.
"""
import json
import os

from dotenv import load_dotenv


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")

load_dotenv(os.path.join(BASE_DIR, ".env"))


DEFAULT_SETTINGS = {
    "email": "",
    "portfolio_url": "",
    "api_url": os.getenv("VISITORLENS_API_URL", ""),
    "tracked_pages": ["Projects", "Resume", "Contact"],

    # Account that sends the report (Gmail needs an App Password)
    "sender_email": "",
    "sender_password": "",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,

    # Daily report sent automatically while the dashboard is open
    "auto_daily_report": False,
    "last_report_date": ""
}


class SettingsManager:

    def __init__(self, path=SETTINGS_PATH):

        self.path = path
        self.settings = self.load()

    def load(self):

        settings = dict(DEFAULT_SETTINGS)

        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as file:
                    settings.update(json.load(file))
            except (OSError, ValueError):
                # A broken file falls back to the defaults.
                pass

        return settings

    def save(self):

        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(self.settings, file, indent=4)

    def get(self, key):

        return self.settings.get(key, DEFAULT_SETTINGS.get(key))

    def update(self, **values):

        self.settings.update(values)
        self.save()
