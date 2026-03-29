from __future__ import annotations

from urllib.parse import urlparse

import requests

from jobmonitor.scraper.base import BaseScraper, JobPosting


class LeverScraper(BaseScraper):
    API_BASE = "https://api.lever.co/v0/postings/{slug}?mode=json"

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
        for job in data if isinstance(data, list) else []:
            categories = job.get("categories", {})
            location = categories.get("location")
            postings.append(
                JobPosting(
                    company=company_name,
                    title=job.get("text", ""),
                    url=job.get("hostedUrl", ""),
                    location=location,
                    posted_date=job.get("createdAt"),
                )
            )
        return postings

    @staticmethod
    def _extract_slug(url: str) -> str | None:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        if "lever.co" in hostname:
            parts = parsed.path.strip("/").split("/")
            if parts and parts[0]:
                return parts[0]
        return None
