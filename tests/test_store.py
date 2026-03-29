import os
import tempfile

from jobmonitor.scraper.base import JobPosting
from jobmonitor.store import PostingStore


def _posting(title="Software Engineer", url="https://example.com/job/1"):
    return JobPosting(company="TestCo", title=title, url=url)


def test_mark_and_check_seen():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = PostingStore(db_path)
        p = _posting()
        assert not store.is_seen(p.uid)
        store.mark_seen(p)
        assert store.is_seen(p.uid)
        store.close()
    finally:
        os.unlink(db_path)


def test_get_new_postings():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = PostingStore(db_path)
        p1 = _posting("Job A", "https://example.com/a")
        p2 = _posting("Job B", "https://example.com/b")
        store.mark_seen(p1)
        new = store.get_new_postings([p1, p2])
        assert len(new) == 1
        assert new[0].title == "Job B"
        store.close()
    finally:
        os.unlink(db_path)


def test_clear():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = PostingStore(db_path)
        store.mark_seen(_posting())
        store.clear()
        assert store.get_recent() == []
        store.close()
    finally:
        os.unlink(db_path)


def test_recent_history():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        store = PostingStore(db_path)
        store.mark_seen(_posting("Job A", "https://example.com/a"))
        store.mark_seen(_posting("Job B", "https://example.com/b"))
        entries = store.get_recent(10)
        assert len(entries) == 2
        assert entries[0]["title"] == "Job B"  # most recent first
        store.close()
    finally:
        os.unlink(db_path)
