from __future__ import annotations

import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from jobmonitor.scraper.base import BaseScraper, JobPosting

JOB_PATTERNS = re.compile(
    r"job|career|position|opening|posting|role|opportunit|vacanc",
    re.IGNORECASE,
)


class GenericHTMLScraper(BaseScraper):
    def scrape(self, company_name: str, career_url: str) -> list[JobPosting]:
        resp = requests.get(
            career_url,
            timeout=self.config.request_timeout,
            headers={"User-Agent": self.config.user_agent},
        )
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        postings: list[JobPosting] = []
        seen_urls: set[str] = set()

        # Find links inside job-related containers
        for container in soup.find_all(
            ["div", "section", "ul", "table"],
            class_=JOB_PATTERNS,
        ) + soup.find_all(attrs={"id": JOB_PATTERNS}):
            for link in container.find_all("a", href=True):
                self._extract_posting(
                    link, company_name, career_url, postings, seen_urls
                )

        # Fallback: scan all links whose text looks job-related
        if not postings:
            for link in soup.find_all("a", href=True):
                text = link.get_text(strip=True)
                if len(text) > 10 and not text.startswith("http"):
                    self._extract_posting(
                        link, company_name, career_url, postings, seen_urls
                    )

        return postings

    def _extract_posting(
        self,
        link: BeautifulSoup,
        company_name: str,
        career_url: str,
        postings: list[JobPosting],
        seen_urls: set[str],
    ) -> None:
        href = link.get("href", "")
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            return

        full_url = urljoin(career_url, href)
        if full_url in seen_urls:
            return
        seen_urls.add(full_url)

        title = link.get_text(strip=True)
        if not title:
            return

        # Try to find location in sibling/parent text
        location = None
        parent = link.parent
        if parent:
            sibling_text = parent.get_text(separator=" | ", strip=True)
            parts = [p.strip() for p in sibling_text.split("|") if p.strip() != title]
            if parts:
                location = parts[0][:100]  # cap length

        postings.append(
            JobPosting(
                company=company_name,
                title=title,
                url=full_url,
                location=location,
            )
        )
