"""
ReportService
-------------
Builds the VisitorLens analytics report and emails it over SMTP.
"""
import smtplib
from datetime import datetime
from email.message import EmailMessage


class ReportService:

    def __init__(self, stats_service, settings_manager):

        self.stats_service = stats_service
        self.settings = settings_manager

    def build_report(self):

        pages = self.settings.get("tracked_pages")
        summary = self.stats_service.get_summary(pages)
        top_page = summary["top_page"]

        lines = [
            "VisitorLens Daily Report",
            datetime.now().strftime("%d %B %Y, %I:%M %p"),
            "",
            f"Total Visits    : {summary['total_visits']}",
            f"Unique Visitors : {summary['unique_visitors']}",
            f"Visits Today    : {summary['today_visits']}",
            ""
        ]

        for page, count in summary["pages"].items():
            lines.append(f"{page:<16}: {count}")

        lines.append("")

        if top_page["page"]:
            lines.append(
                f"Most Viewed Page: {top_page['page']} "
                f"({top_page['visits']} visits)"
            )

        portfolio = self.settings.get("portfolio_url")
        if portfolio:
            lines.append(f"Portfolio       : {portfolio}")

        return "\n".join(lines)

    def send_report(self):

        receiver = self.settings.get("email")
        sender = self.settings.get("sender_email")
        password = self.settings.get("sender_password")

        if not receiver:
            raise ValueError("Enter the report email in Settings first.")

        if not sender or not password:
            raise ValueError(
                "Enter the sender email and app password in Settings first."
            )

        message = EmailMessage()
        message["Subject"] = "VisitorLens Report - " + datetime.now().strftime("%d %b %Y")
        message["From"] = sender
        message["To"] = receiver
        message.set_content(self.build_report())

        server = self.settings.get("smtp_server")
        port = int(self.settings.get("smtp_port"))

        with smtplib.SMTP(server, port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(sender, password)
            smtp.send_message(message)

        self.settings.update(
            last_report_date=datetime.now().strftime("%Y-%m-%d")
        )
