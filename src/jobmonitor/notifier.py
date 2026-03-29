from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from itertools import groupby
from operator import attrgetter

from jobmonitor.config import SmtpConfig
from jobmonitor.scraper.base import JobPosting

logger = logging.getLogger(__name__)


def send_notification(postings: list[JobPosting], config: SmtpConfig) -> None:
    if not config.user or not config.password or not config.notify_to:
        raise ValueError("SMTP_USER, SMTP_PASSWORD, and NOTIFY_TO must be set in .env")

    subject = f"[JobMonitor] {len(postings)} new matching posting(s) found"
    html = _build_html(postings)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.user
    msg["To"] = config.notify_to
    msg.attach(MIMEText(_build_plain(postings), "plain"))
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP(config.host, config.port) as server:
        server.starttls()
        server.login(config.user, config.password)
        server.sendmail(config.user, config.notify_to.split(","), msg.as_string())

    logger.info(f"Email sent to {config.notify_to} with {len(postings)} postings")


def _build_html(postings: list[JobPosting]) -> str:
    sorted_postings = sorted(postings, key=attrgetter("company"))
    rows = ""
    for company, group in groupby(sorted_postings, key=attrgetter("company")):
        for p in group:
            loc = p.location or "N/A"
            rows += (
                f"<tr>"
                f"<td style='padding:8px;border:1px solid #ddd'>{company}</td>"
                f"<td style='padding:8px;border:1px solid #ddd'>"
                f"<a href='{p.url}'>{p.title}</a></td>"
                f"<td style='padding:8px;border:1px solid #ddd'>{loc}</td>"
                f"</tr>"
            )

    return f"""
    <html><body>
    <h2>New Job Postings Found</h2>
    <table style="border-collapse:collapse;width:100%">
    <tr style="background:#f2f2f2">
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Company</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Position</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Location</th>
    </tr>
    {rows}
    </table>
    </body></html>
    """


def _build_plain(postings: list[JobPosting]) -> str:
    lines = ["New Job Postings Found", "=" * 40, ""]
    for p in sorted(postings, key=attrgetter("company")):
        loc = p.location or "N/A"
        lines.append(f"{p.company} | {p.title} | {loc}")
        lines.append(f"  {p.url}")
        lines.append("")
    return "\n".join(lines)
