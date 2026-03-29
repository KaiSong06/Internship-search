from __future__ import annotations

import re
from urllib.parse import urlparse

import requests

from jobmonitor.scraper.base import BaseScraper, JobPosting


class GreenhouseScraper(BaseScraper):
    API_BASE = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"

    def scrape(self, company_name: str, career_url: str) -> list[JobPosting]:
        slug = self._extract_slug(career_url)
        if not slug:
            return []

        resp = requests.get(
            self.API_BASE.format(slug=slug),
            timeout=self.config.request_timeout,
            headers={"User-Agent": self.config.user_agent},
        )
        resp.raise_for_status()
        data = resp.json()

        postings: list[JobPosting] = []
        for job in data.get("jobs", []):
            location = job.get("location", {}).get("name")
            postings.append(
                JobPosting(
                    company=company_name,
                    title=job.get("title", ""),
                    url=job.get("absolute_url", ""),
                    location=location,
                    posted_date=job.get("updated_at"),
                )
            )
        return postings

    @staticmethod
    def _extract_slug(url: str) -> str | None:
        parsed = urlparse(url)
        # boards.greenhouse.io/{slug} or company.greenhouse.io
        if "greenhouse.io" in (parsed.hostname or ""):
            parts = parsed.path.strip("/").split("/")
            if parts and parts[0]:
                return parts[0]
            # subdomain style: {slug}.greenhouse.io
            subdomain = (parsed.hostname or "").split(".")[0]
            if subdomain not in ("boards", "boards-api", "www"):
                return subdomain
        # Fallback: try to extract from URL path
        match = re.search(r"greenhouse\.io/(\w+)", url)
        return match.group(1) if match else None
