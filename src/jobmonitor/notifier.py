from __future__ import annotations

import logging
import smtplib
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from itertools import groupby
from operator import attrgetter
from typing import TYPE_CHECKING

from jobmonitor.config import SmtpConfig
from jobmonitor.scraper.base import JobPosting

if TYPE_CHECKING:
    from jobmonitor.tailoring import TailoredApplication

logger = logging.getLogger(__name__)


def send_notification(
    postings: list[JobPosting],
    config: SmtpConfig,
    applications: list[TailoredApplication] | None = None,
) -> None:
    if not config.user or not config.password or not config.notify_to:
        raise ValueError("SMTP_USER, SMTP_PASSWORD, and NOTIFY_TO must be set in .env")

    applications = applications or []
    app_map = {app.posting.uid: app for app in applications}

    has_tailored = len(applications) > 0
    subject = f"[JobMonitor] {len(postings)} new matching posting(s) found"
    if has_tailored:
        subject += " (with tailored applications)"

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = config.user
    msg["To"] = config.notify_to

    # Email body
    body = MIMEMultipart("alternative")
    body.attach(MIMEText(_build_plain(postings, app_map), "plain"))
    body.attach(MIMEText(_build_html(postings, app_map), "html"))
    msg.attach(body)

    # Attach tailored resume and cover letter files
    for app in applications:
        for path, label in [
            (app.resume_path, "resume"),
            (app.cover_letter_path, "cover_letter"),
        ]:
            if path.exists():
                part = MIMEBase("application", "octet-stream")
                part.set_payload(path.read_bytes())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename=\"{path.name}\"",
                )
                msg.attach(part)

    with smtplib.SMTP(config.host, config.port) as server:
        server.starttls()
        server.login(config.user, config.password)
        server.sendmail(config.user, config.notify_to.split(","), msg.as_string())

    logger.info(f"Email sent to {config.notify_to} with {len(postings)} postings")


def _build_html(
    postings: list[JobPosting],
    app_map: dict[str, TailoredApplication],
) -> str:
    sorted_postings = sorted(postings, key=attrgetter("company"))
    rows = ""
    for company, group in groupby(sorted_postings, key=attrgetter("company")):
        for p in group:
            loc = p.location or "N/A"
            tailored = "Yes" if p.uid in app_map else "No"
            tailored_style = "color:green;font-weight:bold" if p.uid in app_map else "color:#999"
            rows += (
                f"<tr>"
                f"<td style='padding:8px;border:1px solid #ddd'>{company}</td>"
                f"<td style='padding:8px;border:1px solid #ddd'>"
                f"<a href='{p.url}'>{p.title}</a></td>"
                f"<td style='padding:8px;border:1px solid #ddd'>{loc}</td>"
                f"<td style='padding:8px;border:1px solid #ddd;{tailored_style}'>{tailored}</td>"
                f"</tr>"
            )

    note = ""
    if app_map:
        note = "<p><em>Tailored resumes and cover letters are attached to this email.</em></p>"

    return f"""
    <html><body>
    <h2>New Job Postings Found</h2>
    {note}
    <table style="border-collapse:collapse;width:100%">
    <tr style="background:#f2f2f2">
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Company</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Position</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Location</th>
        <th style="padding:8px;border:1px solid #ddd;text-align:left">Tailored</th>
    </tr>
    {rows}
    </table>
    </body></html>
    """


def _build_plain(
    postings: list[JobPosting],
    app_map: dict[str, TailoredApplication],
) -> str:
    lines = ["New Job Postings Found", "=" * 40, ""]
    for p in sorted(postings, key=attrgetter("company")):
        loc = p.location or "N/A"
        tag = " [TAILORED]" if p.uid in app_map else ""
        lines.append(f"{p.company} | {p.title} | {loc}{tag}")
        lines.append(f"  {p.url}")
        lines.append("")
    if app_map:
        lines.append("Tailored resumes and cover letters are attached to this email.")
    return "\n".join(lines)
