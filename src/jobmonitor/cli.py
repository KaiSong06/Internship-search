from __future__ import annotations

import logging
from pathlib import Path

import click

from jobmonitor.config import load_config


@click.group()
@click.option(
    "--config",
    "-c",
    default="config.toml",
    help="Path to config file",
    type=click.Path(),
)
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
@click.pass_context
def main(ctx: click.Context, config: str, verbose: bool) -> None:
    """JobMonitor - Career page monitoring agent."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(Path(config))


@main.command()
@click.pass_context
def run(ctx: click.Context) -> None:
    """Run a single scan cycle (useful for testing)."""
    from jobmonitor.scheduler import run_scan

    config = ctx.obj["config"]
    count = run_scan(config)
    click.echo(f"Scan complete. {count} new matching posting(s) found.")


@main.command()
@click.pass_context
def start(ctx: click.Context) -> None:
    """Start the scheduled monitoring daemon."""
    from jobmonitor.scheduler import start_scheduler

    config = ctx.obj["config"]
    click.echo("Starting scheduler... Press Ctrl+C to stop.")
    start_scheduler(config)


@main.command()
@click.pass_context
def companies(ctx: click.Context) -> None:
    """List companies from the Notion database."""
    from jobmonitor.notion_client import fetch_companies

    config = ctx.obj["config"]
    for c in fetch_companies(config.notion):
        ats = f" ({c.ats_type})" if c.ats_type else ""
        click.echo(f"  {c.name}{ats}: {c.career_url}")


@main.command()
@click.option("--limit", "-n", default=50, help="Number of entries to show")
@click.pass_context
def history(ctx: click.Context, limit: int) -> None:
    """Show recently seen postings."""
    from jobmonitor.store import PostingStore

    config = ctx.obj["config"]
    store = PostingStore(config.storage.db_path)
    try:
        entries = store.get_recent(limit)
        if not entries:
            click.echo("No postings recorded yet.")
            return
        for e in entries:
            status = "notified" if e["notified"] else "seen"
            loc = e["location"] or "N/A"
            click.echo(
                f"  [{status}] {e['company']} | {e['title']} | {loc}"
            )
            click.echo(f"           {e['url']}")
    finally:
        store.close()


@main.command()
@click.confirmation_option(prompt="Clear all seen postings?")
@click.pass_context
def clear(ctx: click.Context) -> None:
    """Clear the seen postings database."""
    from jobmonitor.store import PostingStore

    config = ctx.obj["config"]
    store = PostingStore(config.storage.db_path)
    try:
        store.clear()
        click.echo("Cleared all seen postings.")
    finally:
        store.close()


@main.command()
@click.option("--company", required=True, help="Company name for test posting")
@click.option("--title", required=True, help="Job title for test posting")
@click.option("--url", default="https://example.com/jobs/test", help="Job URL")
@click.option("--description", "-d", default=None, help="Job description text")
@click.pass_context
def tailor(
    ctx: click.Context, company: str, title: str, url: str, description: str | None
) -> None:
    """Generate a tailored resume and cover letter for a test posting."""
    from jobmonitor.scraper.base import JobPosting
    from jobmonitor.tailoring import tailor_application

    config = ctx.obj["config"]
    posting = JobPosting(
        company=company,
        title=title,
        url=url,
        description=description,
    )
    click.echo(f"Tailoring application for: {company} - {title}")
    app = tailor_application(posting, config.tailoring)
    click.echo(f"Resume saved to:       {app.resume_path}")
    click.echo(f"Cover letter saved to: {app.cover_letter_path}")


@main.command(name="config")
@click.pass_context
def show_config(ctx: click.Context) -> None:
    """Print current configuration (secrets redacted)."""
    config = ctx.obj["config"]
    click.echo("Schedule:")
    click.echo(f"  Hours: {config.schedule.start_hour}:00 - {config.schedule.end_hour}:00")
    click.echo(f"  Days: {', '.join(config.schedule.days)}")
    click.echo(f"  Interval: {config.schedule.interval_minutes}m")
    click.echo("Matching:")
    click.echo(f"  Keywords: {config.matching.keywords}")
    click.echo(f"  Exclude: {config.matching.exclude_keywords}")
    click.echo(f"  Locations: {config.matching.locations}")
    click.echo(f"  Require all: {config.matching.require_all_keywords}")
    click.echo("Notion:")
    click.echo(f"  API Key: {'***' + config.notion.api_key[-4:] if len(config.notion.api_key) > 4 else '(not set)'}")
    click.echo(f"  Database: {config.notion.database_id or '(not set)'}")
    click.echo("SMTP:")
    click.echo(f"  Host: {config.smtp.host}:{config.smtp.port}")
    click.echo(f"  User: {config.smtp.user or '(not set)'}")
    click.echo(f"  Notify to: {config.smtp.notify_to or '(not set)'}")
    click.echo("Tailoring:")
    click.echo(f"  Enabled: {config.tailoring.enabled}")
    click.echo(f"  Model: {config.tailoring.model}")
    click.echo(f"  Resume: {config.tailoring.resume_path}")
    click.echo(f"  Projects: {config.tailoring.projects_path}")
    click.echo(f"  Output dir: {config.tailoring.output_dir}")
    api_key = config.tailoring.api_key
    click.echo(f"  API Key: {'***' + api_key[-4:] if len(api_key) > 4 else '(not set)'}")


if __name__ == "__main__":
    main()
