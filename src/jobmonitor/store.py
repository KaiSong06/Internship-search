from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from jobmonitor.scraper.base import JobPosting

SCHEMA = """
CREATE TABLE IF NOT EXISTS seen_postings (
    uid TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    location TEXT,
    first_seen TEXT NOT NULL,
    notified INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_company ON seen_postings(company);
"""


class PostingStore:
    def __init__(self, db_path: str) -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript(SCHEMA)

    def is_seen(self, uid: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM seen_postings WHERE uid = ?", (uid,)
        ).fetchone()
        return row is not None

    def get_new_postings(self, postings: list[JobPosting]) -> list[JobPosting]:
        return [p for p in postings if not self.is_seen(p.uid)]

    def mark_seen(self, posting: JobPosting) -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO seen_postings (uid, company, title, url, location, first_seen) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                posting.uid,
                posting.company,
                posting.title,
                posting.url,
                posting.location,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self.conn.commit()

    def mark_notified(self, uids: list[str]) -> None:
        self.conn.executemany(
            "UPDATE seen_postings SET notified = 1 WHERE uid = ?",
            [(uid,) for uid in uids],
        )
        self.conn.commit()

    def get_recent(self, limit: int = 50) -> list[dict]:
        rows = self.conn.execute(
            "SELECT company, title, url, location, first_seen, notified "
            "FROM seen_postings ORDER BY first_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "company": r[0],
                "title": r[1],
                "url": r[2],
                "location": r[3],
                "first_seen": r[4],
                "notified": bool(r[5]),
            }
            for r in rows
        ]

    def clear(self) -> None:
        self.conn.execute("DELETE FROM seen_postings")
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()
