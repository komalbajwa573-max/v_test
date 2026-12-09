"""
Dashboard
---------
Tkinter desktop dashboard for VisitorLens.

Tabs:
    Overview          - statistics, page views, recent visits
    Tracking Scripts  - copy-paste <script> snippets for the portfolio
    Settings          - email, portfolio URL, API URL, tracked pages

Slow work (calling the Render API, sending email) runs in a background
thread. Results come back through a queue that the Tk main loop reads,
because Tkinter widgets may only be changed from the main thread.
"""
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from services.remote_stats_service import RemoteStatsService
from services.report_service import ReportService
from services.stats_service import StatsService


# ---------- Theme ----------
BG = "#F3F4F6"
CARD = "#FFFFFF"
BORDER = "#E5E7EB"
TEXT = "#111827"
MUTED = "#6B7280"
ACCENT = "#2563EB"
ACCENT_DARK = "#1D4ED8"
HEADER = "#1E293B"
SUCCESS = "#15803D"
ERROR = "#B91C1C"

FONT = "Segoe UI"

AUTO_REFRESH_MS = 60_000


class Dashboard:

    def __init__(self, database_manager, settings_manager):

        self.database_manager = database_manager
        self.settings = settings_manager
        self.stats_service = self.create_stats_service()
        self.report_service = ReportService(self.stats_service, self.settings)

        self.results = queue.Queue()
        self.loading = False

        self.root = tk.Tk()
        self.root.title("VisitorLens - Portfolio Visitor Analytics")
        self.root.geometry("1000x700")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG)

        self.setup_styles()
        self.build_header()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=(12, 20))

        self.build_overview_tab()
        self.build_scripts_tab()
        self.build_settings_tab()

        self.root.after(100, self.check_results)
        self.refresh()
        self.root.after(AUTO_REFRESH_MS, self.auto_refresh)

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def create_stats_service(self):

        api_url = self.settings.get("api_url").strip()

        if api_url:
            return RemoteStatsService(api_url)

        return StatsService(self.database_manager)

    def setup_styles(self):

        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)

        style.configure(
            "TNotebook",
            background=BG,
            bordercolor=BORDER,
            lightcolor=BG,
            darkcolor=BG,
            tabmargins=(0, 0, 0, 0)
        )
        style.configure(
            "TNotebook.Tab",
            font=(FONT, 10),
            padding=(18, 8),
            background="#E5E7EB",
            foreground=MUTED,
            bordercolor=BORDER,
            lightcolor="#E5E7EB"
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", BG)],
            lightcolor=[("selected", BG)],
            foreground=[("selected", TEXT)],
            padding=[("selected", (18, 8))],
            expand=[("selected", (0, 0, 0, 0))]
        )

        style.configure(
            "Primary.TButton",
            font=(FONT, 10, "bold"),
            background=ACCENT,
            foreground="white",
            borderwidth=0,
            padding=(16, 8)
        )
        style.map(
            "Primary.TButton",
            background=[("active", ACCENT_DARK), ("disabled", "#93C5FD")]
        )

        style.configure(
            "TButton",
            background=CARD,
            foreground=TEXT,
            bordercolor=BORDER,
            padding=(16, 8)
        )
        style.map("TButton", background=[("active", BG)])

        style.configure(
            "Page.Horizontal.TProgressbar",
            troughcolor=BG,
            background=ACCENT,
            bordercolor=BG,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=10
        )

        style.configure(
            "Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            rowheight=28,
            bordercolor=BORDER,
            lightcolor=CARD,
            darkcolor=CARD
        )
        style.map(
            "Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", TEXT)]
        )
        style.configure(
            "Treeview.Heading",
            font=(FONT, 9, "bold"),
            background=BG,
            foreground=MUTED,
            relief="flat"
        )

        style.configure(
            "Vertical.TScrollbar",
            background=BG,
            troughcolor=CARD,
            bordercolor=CARD,
            lightcolor=BG,
            darkcolor=BG,
            arrowcolor=MUTED,
            gripcount=0
        )

        style.configure("TEntry", padding=6, fieldbackground=CARD, bordercolor=BORDER)
        style.configure(
            "TCombobox",
            padding=6,
            bordercolor=BORDER,
            arrowcolor=MUTED,
            background=CARD
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", CARD)],
            selectbackground=[("readonly", CARD)],
            selectforeground=[("readonly", TEXT)]
        )
        style.configure("TCheckbutton", background=CARD)

    def make_card(self, parent, title=None):

        card = tk.Frame(
            parent,
            bg=CARD,
            highlightthickness=1,
            highlightbackground=BORDER
        )

        if title:
            tk.Label(
                card,
                text=title,
                bg=CARD,
                fg=TEXT,
                font=(FONT, 11, "bold")
            ).pack(anchor="w", padx=16, pady=(14, 8))

        return card

    # ------------------------------------------------------------------
    # Header
    # ------------------------------------------------------------------

    def build_header(self):

        header = tk.Frame(self.root, bg=HEADER, height=64)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="VisitorLens",
            bg=HEADER,
            fg="white",
            font=(FONT, 16, "bold")
        ).pack(side="left", padx=(20, 10))

        tk.Label(
            header,
            text="Portfolio visitor analytics",
            bg=HEADER,
            fg="#94A3B8",
            font=(FONT, 10)
        ).pack(side="left", pady=(4, 0))

        self.status_label = tk.Label(
            header,
            text="",
            bg=HEADER,
            fg="#CBD5E1",
            font=(FONT, 9)
        )
        self.status_label.pack(side="right", padx=20)

    def set_status(self, text, color="#CBD5E1"):

        self.status_label.config(text=text, fg=color)

    # ------------------------------------------------------------------
    # Overview tab
    # ------------------------------------------------------------------

    def build_overview_tab(self):

        tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(tab, text="Overview")

        # Stat cards
        cards_row = ttk.Frame(tab)
        cards_row.pack(fill="x")

        self.stat_values = {}
        stat_titles = [
            ("total", "Total Visits"),
            ("unique", "Unique Visitors"),
            ("today", "Visits Today"),
            ("top", "Most Viewed Page")
        ]

        for column, (key, title) in enumerate(stat_titles):
            cards_row.columnconfigure(column, weight=1, uniform="stat")

            card = self.make_card(cards_row)
            card.grid(
                row=0,
                column=column,
                sticky="nsew",
                padx=(0 if column == 0 else 12, 0)
            )

            tk.Label(
                card, text=title, bg=CARD, fg=MUTED, font=(FONT, 9)
            ).pack(anchor="w", padx=16, pady=(14, 0))

            value = tk.Label(
                card, text="-", bg=CARD, fg=TEXT, font=(FONT, 22, "bold")
            )
            value.pack(anchor="w", padx=16)

            detail = tk.Label(
                card, text="", bg=CARD, fg=MUTED, font=(FONT, 9)
            )
            detail.pack(anchor="w", padx=16, pady=(0, 14))

            self.stat_values[key] = (value, detail)

        # Buttons (packed first at the bottom so they always keep their size)
        actions = ttk.Frame(tab)
        actions.pack(side="bottom", fill="x", pady=(16, 0))

        self.refresh_button = ttk.Button(
            actions, text="Refresh", style="Primary.TButton", command=self.refresh
        )
        self.refresh_button.pack(side="left")

        self.report_button = ttk.Button(
            actions, text="Send Report", command=self.send_report
        )
        self.report_button.pack(side="left", padx=(10, 0))

        ttk.Button(
            actions, text="Preview Report", command=self.preview_report
        ).pack(side="left", padx=(10, 0))

        tk.Label(
            actions,
            text="Auto-refreshes every minute",
            bg=BG,
            fg=MUTED,
            font=(FONT, 9)
        ).pack(side="right")

        # Page views + recent visits
        body = ttk.Frame(tab)
        body.pack(fill="both", expand=True, pady=(16, 0))
        body.columnconfigure(0, weight=2, uniform="body")
        body.columnconfigure(1, weight=3, uniform="body")
        body.rowconfigure(0, weight=1)

        self.pages_card = self.make_card(body, "Page Views")
        self.pages_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        self.pages_frame = tk.Frame(self.pages_card, bg=CARD)
        self.pages_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        recent_card = self.make_card(body, "Recent Visits")
        recent_card.grid(row=0, column=1, sticky="nsew")

        table_frame = tk.Frame(recent_card, bg=CARD)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.recent_table = ttk.Treeview(
            table_frame,
            columns=("page", "ip", "time"),
            show="headings",
            height=8
        )
        for column, heading, width in [
            ("page", "Page", 110),
            ("ip", "Visitor IP", 140),
            ("time", "Time", 160)
        ]:
            self.recent_table.heading(column, text=heading, anchor="w")
            self.recent_table.column(column, width=width, anchor="w")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.recent_table.yview
        )
        self.recent_table.configure(yscrollcommand=scrollbar.set)
        self.recent_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def show_page_views(self, pages, total):

        for widget in self.pages_frame.winfo_children():
            widget.destroy()

        if not pages:
            tk.Label(
                self.pages_frame,
                text="No tracked pages. Add them in Settings.",
                bg=CARD,
                fg=MUTED
            ).pack(anchor="w")
            return

        self.pages_frame.columnconfigure(1, weight=1)

        for row, page in enumerate(pages):
            count = pages[page]
            percent = (count / total * 100) if total else 0

            tk.Label(
                self.pages_frame, text=page, bg=CARD, fg=TEXT, width=12, anchor="w"
            ).grid(row=row, column=0, sticky="w", pady=8)

            bar = ttk.Progressbar(
                self.pages_frame,
                style="Page.Horizontal.TProgressbar",
                maximum=100,
                value=percent
            )
            bar.grid(row=row, column=1, sticky="ew", padx=10)

            tk.Label(
                self.pages_frame,
                text=f"{count}  ({percent:.0f}%)",
                bg=CARD,
                fg=MUTED,
                width=11,
                anchor="e"
            ).grid(row=row, column=2, sticky="e")

    def show_stats(self, summary, recent):

        total = summary["total_visits"]
        top = summary["top_page"]

        self.set_stat("total", total, "all time")
        self.set_stat("unique", summary["unique_visitors"], "distinct IP addresses")
        self.set_stat("today", summary["today_visits"], datetime.now().strftime("%d %b %Y"))

        if top["page"]:
            self.set_stat("top", top["page"], f"{top['visits']} visits")
        else:
            self.set_stat("top", "-", "no visits yet")

        # Follow the order of tracked pages from Settings.
        tracked = self.settings.get("tracked_pages")
        pages = {page: summary["pages"].get(page, 0) for page in tracked}
        self.show_page_views(pages, total)

        self.recent_table.delete(*self.recent_table.get_children())

        for visit in recent:
            self.recent_table.insert(
                "", "end", values=(visit["page"], visit["ip"], visit["time"])
            )

    def set_stat(self, key, value, detail):

        value_label, detail_label = self.stat_values[key]
        value_label.config(text=str(value))
        detail_label.config(text=detail)

    # ------------------------------------------------------------------
    # Tracking scripts tab
    # ------------------------------------------------------------------

    def build_scripts_tab(self):

        tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(tab, text="Tracking Scripts")

        card = self.make_card(tab, "Tracking Script Generator")
        card.pack(fill="x")

        tk.Label(
            card,
            text=(
                "Paste the script for a page just before the closing </body> tag "
                "of that page on your portfolio. Each time the page is opened, "
                "one visit is recorded."
            ),
            bg=CARD,
            fg=MUTED,
            wraplength=820,
            justify="left"
        ).pack(anchor="w", padx=16)

        picker = tk.Frame(card, bg=CARD)
        picker.pack(fill="x", padx=16, pady=(16, 8))

        tk.Label(picker, text="Page", bg=CARD, fg=TEXT).pack(side="left")

        self.script_page = tk.StringVar()
        self.script_page_box = ttk.Combobox(
            picker, textvariable=self.script_page, state="readonly", width=24
        )
        self.script_page_box.pack(side="left", padx=10)
        self.script_page_box.bind("<<ComboboxSelected>>", lambda e: self.show_script())

        self.script_text = tk.Text(
            card,
            height=5,
            font=("Consolas", 11),
            bg="#F8FAFC",
            fg=TEXT,
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            padx=12,
            pady=12
        )
        self.script_text.pack(fill="x", padx=16)

        buttons = tk.Frame(card, bg=CARD)
        buttons.pack(fill="x", padx=16, pady=16)

        ttk.Button(
            buttons, text="Copy Script", style="Primary.TButton", command=self.copy_script
        ).pack(side="left")

        ttk.Button(
            buttons, text="Copy All Pages", command=self.copy_all_scripts
        ).pack(side="left", padx=(10, 0))

        self.copy_label = tk.Label(buttons, text="", bg=CARD, fg=SUCCESS)
        self.copy_label.pack(side="left", padx=12)

        steps = self.make_card(tab, "How to connect your portfolio")
        steps.pack(fill="x", pady=(16, 0))

        for number, step in enumerate([
            "Choose a page above and click Copy Script.",
            "Paste it into that page of your portfolio, before </body>.",
            "Publish the portfolio and open the page in a browser.",
            "Come back to Overview and click Refresh to see the visit."
        ], start=1):
            tk.Label(
                steps,
                text=f"{number}.  {step}",
                bg=CARD,
                fg=TEXT,
                anchor="w"
            ).pack(fill="x", padx=16, pady=(0, 6))

        tk.Label(
            steps,
            text=(
                "If your site changes pages without reloading (a single-page app), "
                "run the fetch line again each time the page changes."
            ),
            bg=CARD,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w"
        ).pack(fill="x", padx=16, pady=(4, 14))

        self.update_script_pages()

    def make_script(self, page):

        api_url = self.settings.get("api_url").strip().rstrip("/")
        if not api_url:
            api_url = "https://your-visitorlens-server.onrender.com"

        return (
            f"<!-- VisitorLens: {page} -->\n"
            "<script>\n"
            f'fetch("{api_url}/track?page={page}");\n'
            "</script>"
        )

    def update_script_pages(self):

        pages = self.settings.get("tracked_pages")
        self.script_page_box["values"] = pages

        if pages:
            if self.script_page.get() not in pages:
                self.script_page.set(pages[0])
        else:
            self.script_page.set("")

        self.show_script()

    def show_script(self):

        page = self.script_page.get()
        text = self.make_script(page) if page else "Add a tracked page in Settings."

        self.script_text.config(state="normal")
        self.script_text.delete("1.0", "end")
        self.script_text.insert("1.0", text)
        self.script_text.config(state="disabled")

    def copy_to_clipboard(self, text, message):

        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.copy_label.config(text=message)
        self.root.after(2500, lambda: self.copy_label.config(text=""))

    def copy_script(self):

        page = self.script_page.get()
        if page:
            self.copy_to_clipboard(self.make_script(page), f"Copied script for {page}")

    def copy_all_scripts(self):

        pages = self.settings.get("tracked_pages")
        if pages:
            scripts = "\n\n".join(self.make_script(page) for page in pages)
            self.copy_to_clipboard(scripts, f"Copied {len(pages)} scripts")

    # ------------------------------------------------------------------
    # Settings tab
    # ------------------------------------------------------------------

    def build_settings_tab(self):

        tab = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(tab, text="Settings")

        tab.columnconfigure(0, weight=1, uniform="settings")
        tab.columnconfigure(1, weight=1, uniform="settings")

        self.fields = {}

        general = self.make_card(tab, "General")
        general.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        self.add_field(general, "email", "Report email", "Where reports are sent")
        self.add_field(general, "portfolio_url", "Portfolio URL", "Your portfolio website")
        self.add_field(general, "api_url", "API URL", "Your VisitorLens server on Render")
        self.add_field(
            general, "tracked_pages", "Tracked pages", "Comma separated, e.g. Projects, Resume, Contact"
        )

        sender = self.make_card(tab, "Email Sender")
        sender.grid(row=0, column=1, sticky="nsew")

        self.add_field(sender, "sender_email", "Sender Gmail", "Account used to send the report")
        self.add_field(
            sender, "sender_password", "App password", "Gmail > Security > App passwords", secret=True
        )

        self.auto_report = tk.BooleanVar(value=bool(self.settings.get("auto_daily_report")))
        ttk.Checkbutton(
            sender,
            text="Send the daily report automatically",
            variable=self.auto_report
        ).pack(anchor="w", padx=16, pady=(4, 16))

        actions = ttk.Frame(tab)
        actions.grid(row=1, column=0, columnspan=2, sticky="w", pady=(16, 0))

        ttk.Button(
            actions, text="Save Settings", style="Primary.TButton", command=self.save_settings
        ).pack(side="left")

        self.send_now_button = ttk.Button(
            actions, text="Send Report Now", command=self.send_report_now
        )
        self.send_now_button.pack(side="left", padx=(10, 0))

        self.settings_message = tk.Label(actions, text="", bg=BG, fg=SUCCESS)
        self.settings_message.pack(side="left", padx=12)

    def add_field(self, parent, key, label, hint, secret=False):

        tk.Label(
            parent, text=label, bg=CARD, fg=TEXT, font=(FONT, 10, "bold")
        ).pack(anchor="w", padx=16)

        tk.Label(
            parent, text=hint, bg=CARD, fg=MUTED, font=(FONT, 9)
        ).pack(anchor="w", padx=16)

        value = self.settings.get(key)
        if isinstance(value, list):
            value = ", ".join(value)

        variable = tk.StringVar(value=str(value))
        ttk.Entry(
            parent, textvariable=variable, show="*" if secret else ""
        ).pack(fill="x", padx=16, pady=(4, 14))

        self.fields[key] = variable

    def save_settings(self):

        values = {key: var.get().strip() for key, var in self.fields.items()}

        values["tracked_pages"] = [
            page.strip() for page in values["tracked_pages"].split(",") if page.strip()
        ]
        values["auto_daily_report"] = self.auto_report.get()

        email = values["email"]
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            messagebox.showerror("VisitorLens", "Please enter a valid report email.")
            return False

        self.settings.update(**values)

        # The API URL may have changed, so pick the data source again.
        self.stats_service = self.create_stats_service()
        self.report_service.stats_service = self.stats_service

        self.update_script_pages()
        self.settings_message.config(text="Settings saved")
        self.root.after(2500, lambda: self.settings_message.config(text=""))
        self.refresh()
        return True

    # ------------------------------------------------------------------
    # Background work
    # ------------------------------------------------------------------

    def run_in_background(self, kind, task):

        def worker():
            try:
                self.results.put((kind, True, task()))
            except Exception as error:
                self.results.put((kind, False, error))

        threading.Thread(target=worker, daemon=True).start()

    def check_results(self):

        while not self.results.empty():
            kind, ok, value = self.results.get()

            if kind == "stats":
                self.on_stats_loaded(ok, value)
            elif kind == "report":
                self.on_report_sent(ok, value)
            elif kind == "auto_report":
                self.on_auto_report_sent(ok, value)

        self.root.after(100, self.check_results)

    def refresh(self):

        if self.loading:
            return

        self.loading = True
        self.refresh_button.state(["disabled"])
        self.set_status("Loading statistics...")

        service = self.stats_service
        pages = self.settings.get("tracked_pages")

        self.run_in_background(
            "stats",
            lambda: (service.get_summary(pages), service.get_recent_visits(15))
        )

    def auto_refresh(self):

        self.refresh()
        self.root.after(AUTO_REFRESH_MS, self.auto_refresh)

    def on_stats_loaded(self, ok, value):

        self.loading = False
        self.refresh_button.state(["!disabled"])

        if not ok:
            self.set_status(f"Could not load statistics: {value}", "#FCA5A5")
            return

        summary, recent = value
        self.show_stats(summary, recent)

        source = "Render API" if isinstance(self.stats_service, RemoteStatsService) else "Local database"
        self.set_status(f"{source}  |  Updated {datetime.now().strftime('%I:%M:%S %p')}")

        self.check_daily_report()

    # ------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------

    def preview_report(self):

        self.set_status("Building report...")
        self.run_in_background("report", lambda: ("preview", self.report_service.build_report()))

    def send_report_now(self):

        # Save first so the email typed in the form is the one used.
        if self.save_settings():
            self.send_report()

    def send_report(self):

        self.report_button.state(["disabled"])
        self.send_now_button.state(["disabled"])
        self.set_status("Sending report...")
        self.run_in_background("report", lambda: ("sent", self.report_service.send_report()))

    def on_report_sent(self, ok, value):

        self.report_button.state(["!disabled"])
        self.send_now_button.state(["!disabled"])

        if not ok:
            self.set_status("Report failed", "#FCA5A5")
            messagebox.showerror("VisitorLens", f"Could not send the report.\n\n{value}")
            return

        action, text = value

        if action == "preview":
            self.set_status("Report ready")
            self.show_report_window(text)
        else:
            self.set_status("Report sent", "#86EFAC")
            messagebox.showinfo(
                "VisitorLens", f"Report sent to {self.settings.get('email')}"
            )

    def show_report_window(self, text):

        window = tk.Toplevel(self.root)
        window.title("Report Preview")
        window.configure(bg=CARD)
        window.geometry("460x380")

        box = tk.Text(
            window, font=("Consolas", 11), bg=CARD, fg=TEXT,
            relief="flat", padx=20, pady=20
        )
        box.insert("1.0", text)
        box.config(state="disabled")
        box.pack(fill="both", expand=True)

    def check_daily_report(self):

        today = datetime.now().strftime("%Y-%m-%d")

        if (
            self.settings.get("auto_daily_report")
            and self.settings.get("last_report_date") != today
            and self.settings.get("email")
            and self.settings.get("sender_email")
        ):
            # Mark first so a slow send is not started twice.
            self.settings.update(last_report_date=today)
            self.run_in_background("auto_report", self.report_service.send_report)

    def on_auto_report_sent(self, ok, value):

        if ok:
            self.set_status("Daily report sent", "#86EFAC")
        else:
            self.settings.update(last_report_date="")
            self.set_status(f"Daily report failed: {value}", "#FCA5A5")

    # ------------------------------------------------------------------

    def start(self):

        self.root.mainloop()
