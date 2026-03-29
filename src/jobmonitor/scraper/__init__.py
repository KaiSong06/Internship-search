from __future__ import annotations

from urllib.parse import urlparse

from jobmonitor.config import ScraperConfig
from jobmonitor.scraper.base import BaseScraper, JobPosting
from jobmonitor.scraper.generic import GenericHTMLScraper
from jobmonitor.scraper.greenhouse import GreenhouseScraper
from jobmonitor.scraper.lever import LeverScraper

__all__ = ["BaseScraper", "JobPosting", "get_scraper"]

SCRAPER_REGISTRY: dict[str, type[BaseScraper]] = {
    "generic": GenericHTMLScraper,
    "greenhouse": GreenhouseScraper,
    "lever": LeverScraper,
}


def _detect_ats(url: str) -> str | None:
    host = urlparse(url).hostname or ""
    if "greenhouse.io" in host:
        return "greenhouse"
    if "lever.co" in host:
        return "lever"
    return None


def get_scraper(ats_type: str | None, url: str, config: ScraperConfig) -> BaseScraper:
    resolved = ats_type or _detect_ats(url) or "generic"
    cls = SCRAPER_REGISTRY.get(resolved, GenericHTMLScraper)
    return cls(config)
