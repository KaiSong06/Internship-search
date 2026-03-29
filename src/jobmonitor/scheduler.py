from __future__ import annotations

import logging
import time

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from jobmonitor.config import AppConfig
from jobmonitor.matcher import filter_postings
from jobmonitor.notion_client import fetch_companies
from jobmonitor.notifier import send_notification
from jobmonitor.scraper import get_scraper
from jobmonitor.store import PostingStore
from jobmonitor.tailoring import tailor_applications

logger = logging.getLogger(__name__)


def run_scan(config: AppConfig) -> int:
    """Run a single scan cycle. Returns count of new matching postings."""
    logger.info("Starting scan cycle...")
    companies = fetch_companies(config.notion)
    store = PostingStore(config.storage.db_path)
    all_new = []

    try:
        for i, company in enumerate(companies):
            scraper = get_scraper(company.ats_type, company.career_url, config.scraper)
            try:
                postings = scraper.scrape(company.name, company.career_url)
                logger.info(
                    f"[{company.name}] Found {len(postings)} total postings"
                )
            except Exception:
                logger.exception(f"Failed to scrape {company.name}")
                continue

            matched = filter_postings(postings, config.matching)
            new = store.get_new_postings(matched)

            for p in new:
                store.mark_seen(p)
            all_new.extend(new)

            logger.info(
                f"[{company.name}] {len(matched)} matched, {len(new)} new"
            )

            # Rate limiting between companies
            if i < len(companies) - 1:
                time.sleep(config.scraper.rate_limit_seconds)

        if all_new:
            # Tailor resumes and cover letters before sending
            applications = tailor_applications(all_new, config.tailoring)
            if applications:
                logger.info(
                    f"Generated {len(applications)} tailored application(s)"
                )

            send_notification(all_new, config.smtp, applications)
            store.mark_notified([p.uid for p in all_new])
            logger.info(f"Notified about {len(all_new)} new postings")
        else:
            logger.info("No new matching postings found")

    finally:
        store.close()

    return len(all_new)


def start_scheduler(config: AppConfig) -> None:
    """Start the blocking scheduler to run scans on a cron schedule."""
    scheduler = BlockingScheduler()

    days = ",".join(config.schedule.days)
    trigger = CronTrigger(
        day_of_week=days,
        hour=f"{config.schedule.start_hour}-{config.schedule.end_hour}",
        minute=0,
    )

    logger.info(
        f"Scheduling scans: {days}, "
        f"{config.schedule.start_hour}:00-{config.schedule.end_hour}:00, "
        f"every {config.schedule.interval_minutes}m"
    )

    # Run once immediately on start
    run_scan(config)

    scheduler.add_job(
        run_scan,
        trigger,
        args=[config],
        misfire_grace_time=300,
        name="job_scan",
    )

    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
        scheduler.shutdown()
