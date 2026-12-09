from datetime import datetime

from flask import Flask, jsonify, request

from database.db_manager import DatabaseManager
from services.stats_service import StatsService
from services.tracker_service import TrackerService


DEFAULT_PAGES = ["Projects", "Resume", "Contact"]


app = Flask(__name__)
app.json.sort_keys = False  # keep pages in the order requested

db = DatabaseManager()
db.create_tables()

tracker = TrackerService(db)
stats = StatsService(db)


def get_visitor_ip():

    # Render sits behind a proxy, so the real visitor IP is the
    # first address in X-Forwarded-For, not request.remote_addr.
    forwarded = request.headers.get("X-Forwarded-For", "")

    if forwarded:
        return forwarded.split(",")[0].strip()

    return request.remote_addr


@app.after_request
def allow_cross_origin(response):

    # Lets the tracking script run from any portfolio website.
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.route("/")
def home():

    return "VisitorLens API Running"


@app.route("/health")
def health():

    # Endpoint for UptimeRobot to ping every 5 minutes.
    return jsonify({"status": "ok"})


@app.route("/track")
def track():

    page_name = request.args.get("page", "Home")[:100]
    visitor_ip = get_visitor_ip()

    print("Visitor:", visitor_ip, "Page:", page_name)

    tracker.track_visit(
        page_name,
        visitor_ip,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    return "Visitor Tracked"


@app.route("/stats")
def get_stats():

    pages_param = request.args.get("pages", "")
    pages = [p.strip() for p in pages_param.split(",") if p.strip()]

    return jsonify(stats.get_summary(pages or DEFAULT_PAGES))


@app.route("/recent")
def get_recent():

    limit = request.args.get("limit", 10, type=int)
    limit = max(1, min(limit, 100))

    return jsonify(stats.get_recent_visits(limit))
