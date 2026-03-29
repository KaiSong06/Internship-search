from __future__ import annotations

import logging
from dataclasses import dataclass

from notion_client import Client

from jobmonitor.config import NotionConfig

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Company:
    name: str
    career_url: str
    ats_type: str | None = None


def fetch_companies(config: NotionConfig) -> list[Company]:
    if not config.api_key or not config.database_id:
        raise ValueError(
            "NOTION_API_KEY and NOTION_DATABASE_ID must be set in .env"
        )

    client = Client(auth=config.api_key)
    companies: list[Company] = []
    cursor = None

    while True:
        kwargs: dict = {"database_id": config.database_id, "page_size": 100}
        if cursor:
            kwargs["start_cursor"] = cursor

        response = client.databases.query(**kwargs)

        for page in response.get("results", []):
            props = page.get("properties", {})
            company = _parse_page(props)
            if company:
                companies.append(company)
            else:
                logger.warning("Skipping page with missing Company Name or Career URL")

        if not response.get("has_more"):
            break
        cursor = response.get("next_cursor")

    logger.info(f"Fetched {len(companies)} companies from Notion")
    return companies


def _parse_page(props: dict) -> Company | None:
    # Extract Company Name (title property)
    name_prop = props.get("Company Name", {})
    title_parts = name_prop.get("title", [])
    name = "".join(part.get("plain_text", "") for part in title_parts).strip()

    # Extract Career URL (url property)
    url_prop = props.get("Career URL", {})
    career_url = url_prop.get("url", "")

    if not name or not career_url:
        return None

    # Extract optional ATS Type (select property)
    ats_prop = props.get("ATS Type", {})
    ats_select = ats_prop.get("select")
    ats_type = ats_select.get("name").lower() if ats_select else None

    return Company(name=name, career_url=career_url, ats_type=ats_type)
