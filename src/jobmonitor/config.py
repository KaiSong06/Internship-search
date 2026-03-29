from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class ScheduleConfig:
    start_hour: int = 8
    end_hour: int = 18
    days: list[str] = field(default_factory=lambda: ["mon", "tue", "wed", "thu", "fri"])
    interval_minutes: int = 60


@dataclass(frozen=True)
class MatchConfig:
    keywords: list[str] = field(default_factory=list)
    exclude_keywords: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    case_sensitive: bool = False
    require_all_keywords: bool = False


@dataclass(frozen=True)
class StorageConfig:
    db_path: str = "seen_postings.db"


@dataclass(frozen=True)
class ScraperConfig:
    request_timeout: int = 15
    user_agent: str = "JobMonitor/0.1"
    rate_limit_seconds: int = 2


@dataclass(frozen=True)
class NotionConfig:
    api_key: str = ""
    database_id: str = ""


@dataclass(frozen=True)
class SmtpConfig:
    host: str = "smtp.gmail.com"
    port: int = 587
    user: str = ""
    password: str = ""
    notify_to: str = ""


@dataclass(frozen=True)
class TailoringConfig:
    enabled: bool = True
    api_key: str = ""
    model: str = "claude-sonnet-4-20250514"
    resume_path: str = "profile/resume.md"
    projects_path: str = "profile/projects.toml"
    output_dir: str = "output"


@dataclass(frozen=True)
class AppConfig:
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    matching: MatchConfig = field(default_factory=MatchConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    scraper: ScraperConfig = field(default_factory=ScraperConfig)
    notion: NotionConfig = field(default_factory=NotionConfig)
    smtp: SmtpConfig = field(default_factory=SmtpConfig)
    tailoring: TailoringConfig = field(default_factory=TailoringConfig)


def load_config(config_path: Path = Path("config.toml")) -> AppConfig:
    load_dotenv()

    if config_path.exists():
        with open(config_path, "rb") as f:
            raw = tomllib.load(f)
    else:
        raw = {}

    schedule_raw = raw.get("schedule", {})
    schedule = ScheduleConfig(
        start_hour=schedule_raw.get("start_hour", 8),
        end_hour=schedule_raw.get("end_hour", 18),
        days=schedule_raw.get("days", ["mon", "tue", "wed", "thu", "fri"]),
        interval_minutes=schedule_raw.get("interval_minutes", 60),
    )

    match_raw = raw.get("matching", {})
    match_opts = match_raw.get("options", {})
    matching = MatchConfig(
        keywords=match_raw.get("keywords", []),
        exclude_keywords=match_raw.get("exclude_keywords", []),
        locations=match_raw.get("locations", []),
        case_sensitive=match_opts.get("case_sensitive", False),
        require_all_keywords=match_opts.get("require_all_keywords", False),
    )

    storage_raw = raw.get("storage", {})
    storage = StorageConfig(db_path=storage_raw.get("db_path", "seen_postings.db"))

    scraper_raw = raw.get("scraper", {})
    scraper = ScraperConfig(
        request_timeout=scraper_raw.get("request_timeout", 15),
        user_agent=scraper_raw.get("user_agent", "JobMonitor/0.1"),
        rate_limit_seconds=scraper_raw.get("rate_limit_seconds", 2),
    )

    notion = NotionConfig(
        api_key=os.getenv("NOTION_API_KEY", ""),
        database_id=os.getenv("NOTION_DATABASE_ID", ""),
    )

    smtp = SmtpConfig(
        host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        port=int(os.getenv("SMTP_PORT", "587")),
        user=os.getenv("SMTP_USER", ""),
        password=os.getenv("SMTP_PASSWORD", ""),
        notify_to=os.getenv("NOTIFY_TO", ""),
    )

    tailoring_raw = raw.get("tailoring", {})
    tailoring = TailoringConfig(
        enabled=tailoring_raw.get("enabled", True),
        api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        model=tailoring_raw.get("model", "claude-sonnet-4-20250514"),
        resume_path=tailoring_raw.get("resume_path", "profile/resume.md"),
        projects_path=tailoring_raw.get("projects_path", "profile/projects.toml"),
        output_dir=tailoring_raw.get("output_dir", "output"),
    )

    return AppConfig(
        schedule=schedule,
        matching=matching,
        storage=storage,
        scraper=scraper,
        notion=notion,
        smtp=smtp,
        tailoring=tailoring,
    )
