# VisitorLens

Portfolio visitor tracking and analytics, built in Python.

A small script on each page of a portfolio website reports every visit to a
Flask API hosted on Render. The API stores visits in SQLite, and a Tkinter
desktop dashboard shows the statistics and emails reports.

## Features

- Visit tracking per page, with visitor IP and timestamp
- Total visits, unique visitors, visits today and the most viewed page
- Page views with percentage bars
- Recent visits table
- Refresh button, plus automatic refresh every minute
- Tracking script generator with copy buttons
- Settings saved in `settings.json`, API address in `.env`
- Email report: preview, send now, or send automatically once a day
- Health check endpoint for UptimeRobot, to keep the free Render server awake

## Tech stack

| Part | Technology |
|---|---|
| Backend API | Python, Flask, gunicorn |
| Database | SQLite (`sqlite3`) |
| Desktop dashboard | Tkinter / ttk |
| Email | `smtplib` with a Gmail App Password |
| Configuration | `.env` (python-dotenv) and `settings.json` |
| Hosting | Render (API), UptimeRobot (keep-alive) |

## How it works

```
Portfolio website
  page loads -> fetch(".../track?page=Projects")
        |
        v
Flask API on Render                      api/server.py
  TrackerService -> DatabaseManager -> SQLite
  StatsService   -> /stats and /recent (JSON)
        |
        v
Tkinter dashboard                        ui/dashboard.py
  RemoteStatsService   reads statistics from the API
  ReportService        builds and emails the report
  SettingsManager      reads .env and settings.json
```

## Project structure

```
VisitorLens/
├── api/
│   └── server.py                  Flask API: /track /stats /recent /health
├── config/
│   └── settings_manager.py        Loads .env, loads and saves settings.json
├── database/
│   └── db_manager.py              All SQLite queries
├── models/
│   └── visit.py                   Visit class (page, IP, time)
├── services/
│   ├── tracker_service.py         Records a visit
│   ├── stats_service.py           Statistics from the local database
│   ├── remote_stats_service.py    Statistics from the Render API
│   └── report_service.py          Builds and emails the report
├── ui/
│   └── dashboard.py               Tkinter dashboard
├── data/                          visitorlens.db is created here
├── main.py                        Starts the dashboard
├── send_report.py                 Sends the report from the command line
├── run_server.py                  Runs the API on your computer (port 8000)
├── render_start.py                Entry point for gunicorn on Render
├── requirements.txt
├── .env.example                   Template for .env
├── README.md
└── SETUP.md                       Step-by-step setup guide
```

## Quick start

Needs Python 3.9 or newer with Tkinter.

```
git clone https://github.com/K-S-King/VisistorLens.git
cd VisistorLens
python -m pip install -r requirements.txt
copy .env.example .env        (macOS / Linux: cp .env.example .env)
python main.py
```

Set `VISITORLENS_API_URL` in `.env` to your API address before starting.

**Full setup guide**, including email reports, Render deployment and
UptimeRobot: [SETUP.md](SETUP.md)

## Configuration files

| File | What it holds | In git? |
|---|---|---|
| `.env` | `VISITORLENS_API_URL`, the address of the API | No |
| `.env.example` | Template for `.env` | Yes |
| `settings.json` | Report email, Gmail sender and app password, tracked pages, saved API URL. Created by the dashboard. | No |
| `data/visitorlens.db` | The SQLite database | No |

An API URL saved in the dashboard's Settings tab takes priority over `.env`.
To use the `.env` value again, delete the `"api_url"` line from
`settings.json` and restart the dashboard.

## Using the dashboard

**Overview:** statistic cards, page views with percentage bars, recent visits,
and the **Refresh**, **Send Report** and **Preview Report** buttons. The header
shows where the data comes from and when it was last updated.

**Tracking Scripts:** pick a page to get its script, then click **Copy Script**
or **Copy All Pages**.

**Settings:** report email, portfolio URL, API URL, tracked pages, the Gmail
account that sends reports, and the daily report option. **Save Settings**
stores them; **Send Report Now** saves and emails the report straight away.

## Adding tracking to your website

Copy the script for each page from the **Tracking Scripts** tab and paste it
just before `</body>` on that page:

```html
<!-- VisitorLens: Projects -->
<script>
fetch("https://visistorlens-2.onrender.com/track?page=Projects");
</script>
```

If your website changes pages without reloading, only a full reload is
counted. [SETUP.md](SETUP.md#if-only-a-refresh-is-counted) shows how to send
the visit on every page change instead.

## Email reports

Reports are sent from a Gmail account using an App Password; see
[SETUP.md](SETUP.md#7-set-up-email-reports). Send one with **Send Report Now**
(Settings) or **Send Report** (Overview), tick **Send the daily report
automatically**, or schedule `python send_report.py`.

Sample report:

```
VisitorLens Daily Report
05 December 2026, 08:48 PM

Total Visits    : 60
Unique Visitors : 42
Visits Today    : 33

Projects        : 38
Resume          : 11
Contact         : 11

Most Viewed Page: Projects (38 visits)
```

## API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | Shows "VisitorLens API Running" |
| `GET /track?page=Projects` | Records a visit |
| `GET /stats?pages=Projects,Resume,Contact` | Summary statistics (JSON) |
| `GET /recent?limit=10` | Latest visits (JSON, up to 100) |
| `GET /health` | Health check for UptimeRobot |

## Deployment

The API runs on Render with `gunicorn render_start:app`, and UptimeRobot pings
`/health` every 5 minutes so the free server stays awake. Step-by-step:
[SETUP.md](SETUP.md#9-deploy-the-api-on-render).

On the free plan the Render disk is temporary: the SQLite database is reset
every time the service redeploys or restarts.

To run the API on your own computer: `python run_server.py` (port 8000).

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| Visits count only when the page is refreshed | The website changes pages without reloading. See [SETUP.md](SETUP.md#if-only-a-refresh-is-counted). After changing the site, upload the new build to your host. |
| All counts went back to 0 | Render redeployed or restarted and its temporary disk was reset. |
| "Could not load statistics" | Render is waking up (wait up to a minute and click Refresh), or the API URL in Settings / `.env` is wrong. |
| Report fails to send | Use a Gmail **App Password**, not your normal password, and check the sender Gmail address. |
| `ModuleNotFoundError: No module named 'flask'` or `'dotenv'` | Run `python -m pip install -r requirements.txt`. |
| `No module named 'tkinter'` | Windows: re-run the Python installer and tick "tcl/tk and IDLE". Ubuntu: `sudo apt install python3-tk`. |

## Classes and OOP design

| Class | File | Responsibility |
|---|---|---|
| `Visit` | `models/visit.py` | Holds one visit: page, visitor IP, time |
| `DatabaseManager` | `database/db_manager.py` | Opens SQLite and runs every query |
| `TrackerService` | `services/tracker_service.py` | Creates a `Visit` and saves it |
| `StatsService` | `services/stats_service.py` | Statistics from the local database |
| `RemoteStatsService` | `services/remote_stats_service.py` | The same statistics, fetched from the API |
| `ReportService` | `services/report_service.py` | Builds the report text and sends the email |
| `SettingsManager` | `config/settings_manager.py` | Reads `.env`, loads and saves `settings.json` |
| `Dashboard` | `ui/dashboard.py` | The Tkinter window |

- **Encapsulation:** only `DatabaseManager` writes SQL; the other classes call
  its methods.
- **Layered design:** API and dashboard → services → database manager →
  SQLite.
- **Polymorphism:** `StatsService` and `RemoteStatsService` both provide
  `get_summary()` and `get_recent_visits()`, so the dashboard and the report
  work with either one without knowing which it has.
- **Threads:** slow work (API calls, sending email) runs in a background
  thread, so the window never freezes.
