"""
RemoteStatsService
------------------
Reads statistics from the VisitorLens API hosted on Render.

Visits are stored in the SQLite database on the Render server, so the
desktop dashboard asks the API for them instead of reading a local file.
"""
import json
import urllib.parse
import urllib.request


class RemoteStatsService:

    # Render's free plan can take ~50 seconds to wake up.
    TIMEOUT_SECONDS = 60

    def __init__(self, api_url):

        self.api_url = api_url.rstrip("/")

    def _get_json(self, path, params):

        url = (
            self.api_url + path + "?" + urllib.parse.urlencode(params)
        )

        with urllib.request.urlopen(url, timeout=self.TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_summary(self, pages):

        return self._get_json("/stats", {"pages": ",".join(pages)})

    def get_recent_visits(self, limit=10):

        return self._get_json("/recent", {"limit": limit})
