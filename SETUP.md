# VisitorLens Setup Guide

Step-by-step instructions to install VisitorLens, connect it to a website and
deploy the API. For an overview of the project, see [README.md](README.md).

## Contents

1. [Requirements](#1-requirements)
2. [Download the project](#2-download-the-project)
3. [Install the Python packages](#3-install-the-python-packages)
4. [Create the .env file](#4-create-the-env-file)
5. [Start the dashboard](#5-start-the-dashboard)
6. [Fill in the Settings tab](#6-fill-in-the-settings-tab)
7. [Set up email reports](#7-set-up-email-reports)
8. [Add tracking to your website](#8-add-tracking-to-your-website)
9. [Deploy the API on Render](#9-deploy-the-api-on-render)
10. [Keep Render awake with UptimeRobot](#10-keep-render-awake-with-uptimerobot)
11. [Run the API on your computer (optional)](#11-run-the-api-on-your-computer-optional)
12. [Check that everything works](#12-check-that-everything-works)

---

## 1. Requirements

- **Python 3.9 or newer.** Check with:

  ```
  python --version
  ```

  On Windows, download it from https://www.python.org/downloads/ and tick
  **Add python.exe to PATH** during installation.

- **Tkinter**, for the dashboard window. It comes with the Windows and macOS
  installers from python.org. Check with:

  ```
  python -c "import tkinter; print('Tkinter OK')"
  ```

  If it is missing:
  - Windows: re-run the Python installer, choose **Modify** and tick
    **tcl/tk and IDLE**.
  - Ubuntu / Debian: `sudo apt install python3-tk`
  - macOS with Homebrew: `brew install python-tk`

- **Git**, to download the project (or download the ZIP from GitHub).

## 2. Download the project

```
git clone https://github.com/K-S-King/VisistorLens.git
cd VisistorLens
```

## 3. Install the Python packages

```
python -m pip install -r requirements.txt
```

This installs:

| Package | Used for |
|---|---|
| `flask` | The API server |
| `gunicorn` | Running the API on Render |
| `python-dotenv` | Reading the `.env` file |

Tkinter, `sqlite3`, `smtplib` and `urllib` come with Python.

> Use `python -m pip install -r requirements.txt`. Writing
> `python pip install requirements.txt` fails, because `pip` is a module and
> the requirements file needs `-r`.

## 4. Create the .env file

`.env` holds the address of your VisitorLens API. Copy the template:

```
copy .env.example .env
```

On macOS / Linux use `cp .env.example .env`.

Open `.env` and set the address:

```
VISITORLENS_API_URL=https://visistorlens-2.onrender.com
```

Use your own Render address if you deploy your own API
([step 9](#9-deploy-the-api-on-render)). `.env` is listed in `.gitignore`, so
it is never pushed to GitHub.

## 5. Start the dashboard

```
python main.py
```

The VisitorLens window opens on the **Overview** tab. The header shows
"Loading statistics..." and then "Render API | Updated ...".

The first load can take up to a minute if the Render server was asleep.

## 6. Fill in the Settings tab

Open the **Settings** tab:

| Field | What to enter |
|---|---|
| Report email | The address that receives reports |
| Portfolio URL | Your website, shown in the report |
| API URL | Filled in from `.env`. Change it only to use another server. |
| Tracked pages | The page names to count, comma separated, e.g. `Projects, Resume, Contact` |

Click **Save Settings**. The settings are stored in `settings.json`, which is
also kept out of git.

An API URL saved here takes priority over `.env`. To use the `.env` value
again, close the dashboard, delete the `"api_url"` line from `settings.json`,
and start it again. (An empty API URL means "read the local database".)

## 7. Set up email reports

Gmail needs an **App Password**; your normal Gmail password will not work.

1. Turn on 2-Step Verification for the Gmail account that will send reports:
   Google Account > Security > 2-Step Verification.
2. Create an App Password: Google Account > Security > App passwords. Give it
   a name such as "VisitorLens" and copy the 16-letter password.
3. In the dashboard's **Settings** tab, under **Email Sender**, enter:
   - **Sender Gmail:** the Gmail address from step 1
   - **App password:** the 16-letter password, without spaces
4. Click **Send Report Now**. The header shows "Report sent" and the report
   arrives at the **Report email** address.

**Daily report:** tick **Send the daily report automatically**. The report is
then sent once a day while the dashboard is open.

**Daily report with the dashboard closed:** schedule this command with
Windows Task Scheduler (or cron on macOS / Linux):

```
python send_report.py
```

Set the task's "Start in" folder to the VisitorLens folder, so it finds
`.env` and `settings.json`.

Never share `settings.json`: it contains the app password. If an app password
is ever exposed, delete it in Google Account > Security > App passwords and
create a new one.

## 8. Add tracking to your website

1. In the dashboard, open **Tracking Scripts**.
2. Choose a page and click **Copy Script**.
3. Paste the script into that page of your website, just before `</body>`:

   ```html
   <!-- VisitorLens: Projects -->
   <script>
   fetch("https://visistorlens-2.onrender.com/track?page=Projects");
   </script>
   ```

4. Repeat for every tracked page.
5. Publish the website, open a page in your browser, and click **Refresh** in
   the dashboard. The visit appears under **Recent Visits**.

### If only a refresh is counted

Some websites change pages without reloading: they load the next page in the
background and swap the content in. The script at the bottom of the page
then runs only on a full load, so clicking between pages is not counted.

For these websites, send the visit from the code that changes the page:

```js
const VISITORLENS_API = "https://visistorlens-2.onrender.com";

function trackVisit(pageName) {
  fetch(VISITORLENS_API + "/track?page=" + encodeURIComponent(pageName),
        { keepalive: true }).catch(() => {});
}

// call it on the first load and after every page change
trackVisit("Projects");
```

Rebuild the website if it has a build step, and upload the new files to your
host. Until the new files are live, the old behaviour stays.

## 9. Deploy the API on Render

Skip this step if you use an API that is already running.

1. Push the project to your own GitHub repository.
2. Sign in at https://render.com and click **New > Web Service**.
3. Connect the GitHub repository.
4. Fill in:

   | Setting | Value |
   |---|---|
   | Runtime | Python 3 |
   | Build command | `pip install -r requirements.txt` |
   | Start command | `gunicorn render_start:app` |
   | Instance type | Free |

5. Click **Create Web Service** and wait for the deploy to finish.
6. Open the service address in a browser. It should show
   `VisitorLens API Running`.
7. Put the address in `.env` as `VISITORLENS_API_URL`
   ([step 4](#4-create-the-env-file)).

**Important:** on the free plan the Render disk is temporary. The SQLite
database is reset every time the service redeploys or restarts, including
after every push to the deployed branch. Test after a deploy has finished.

## 10. Keep Render awake with UptimeRobot

Render's free plan sleeps after 15 minutes without traffic, and the first
request after that takes about 50 seconds. UptimeRobot pings the API every
5 minutes so it stays awake.

1. Sign up at https://uptimerobot.com (free).
2. Click **Add New Monitor**.
3. Monitor type: **HTTP(s)**.
4. Friendly name: `VisitorLens`
5. URL: `https://visistorlens-2.onrender.com/health` (use your own address)
6. Monitoring interval: **5 minutes**.
7. Click **Create Monitor**. The monitor turns green ("Up") within a few
   minutes.

## 11. Run the API on your computer (optional)

Useful for testing without Render:

```
python run_server.py
```

The API runs at `http://127.0.0.1:8000`. In the dashboard's Settings, set
**API URL** to `http://127.0.0.1:8000` and click **Save Settings**.

Test it by opening this address in a browser, then clicking **Refresh**:

```
http://127.0.0.1:8000/track?page=Projects
```

Leave **API URL** empty to make the dashboard read the local
`data/visitorlens.db` directly.

## 12. Check that everything works

- [ ] `python main.py` opens the dashboard without errors
- [ ] The header shows "Render API | Updated ..." after loading
- [ ] Opening a tracked page of your website adds a row to **Recent Visits**
      after **Refresh**
- [ ] Clicking between pages (not only refreshing) increases the counts
- [ ] **Preview Report** shows the report text
- [ ] **Send Report Now** delivers the email
- [ ] The UptimeRobot monitor shows "Up"

For other problems, see **Troubleshooting** in [README.md](README.md#troubleshooting).
