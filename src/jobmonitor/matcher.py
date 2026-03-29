from __future__ import annotations

from jobmonitor.config import MatchConfig
from jobmonitor.scraper.base import JobPosting


def filter_postings(
    postings: list[JobPosting], config: MatchConfig
) -> list[JobPosting]:
    return [p for p in postings if _matches(p, config)]


def _matches(posting: JobPosting, config: MatchConfig) -> bool:
    desc = posting.description or ""
    searchable = _normalize(f"{posting.title} {desc}", config.case_sensitive)

    # Check exclude keywords first
    for kw in config.exclude_keywords:
        if _normalize(kw, config.case_sensitive) in searchable:
            return False

    # Check include keywords
    if config.keywords:
        normalized_kws = [_normalize(kw, config.case_sensitive) for kw in config.keywords]
        if config.require_all_keywords:
            if not all(kw in searchable for kw in normalized_kws):
                return False
        else:
            if not any(kw in searchable for kw in normalized_kws):
                return False

    # Check location
    if config.locations and posting.location:
        loc = _normalize(posting.location, config.case_sensitive)
        if not any(_normalize(l, config.case_sensitive) in loc for l in config.locations):
            return False

    return True


def _normalize(text: str, case_sensitive: bool) -> str:
    return text if case_sensitive else text.lower()
