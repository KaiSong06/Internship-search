from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass

from jobmonitor.config import ScraperConfig


@dataclass(frozen=True)
class JobPosting:
    company: str
    title: str
    url: str
    location: str | None = None
    posted_date: str | None = None
    description: str | None = None

    @property
    def uid(self) -> str:
        return hashlib.sha256(f"{self.company}|{self.url}".encode()).hexdigest()


class BaseScraper(ABC):
    def __init__(self, config: ScraperConfig) -> None:
        self.config = config

    @abstractmethod
    def scrape(self, company_name: str, career_url: str) -> list[JobPosting]: ...
