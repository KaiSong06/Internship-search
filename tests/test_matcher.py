from jobmonitor.config import MatchConfig
from jobmonitor.matcher import filter_postings
from jobmonitor.scraper.base import JobPosting


def _posting(title="Software Engineer", location=None, description=None):
    return JobPosting(
        company="TestCo",
        title=title,
        url=f"https://example.com/jobs/{title.replace(' ', '-').lower()}",
        location=location,
        description=description,
    )


def test_keyword_match():
    config = MatchConfig(keywords=["software engineer"])
    result = filter_postings([_posting("Software Engineer")], config)
    assert len(result) == 1


def test_keyword_no_match():
    config = MatchConfig(keywords=["data scientist"])
    result = filter_postings([_posting("Software Engineer")], config)
    assert len(result) == 0


def test_exclude_keyword():
    config = MatchConfig(keywords=["engineer"], exclude_keywords=["senior"])
    postings = [_posting("Senior Software Engineer"), _posting("Software Engineer")]
    result = filter_postings(postings, config)
    assert len(result) == 1
    assert result[0].title == "Software Engineer"


def test_require_all_keywords():
    config = MatchConfig(
        keywords=["software", "intern"], require_all_keywords=True
    )
    result = filter_postings(
        [_posting("Software Engineer Intern"), _posting("Software Engineer")],
        config,
    )
    assert len(result) == 1
    assert "Intern" in result[0].title


def test_location_filter():
    config = MatchConfig(keywords=["engineer"], locations=["Remote"])
    postings = [
        _posting("Software Engineer", location="Remote"),
        _posting("Software Engineer", location="On-site NYC"),
    ]
    result = filter_postings(postings, config)
    assert len(result) == 1
    assert result[0].location == "Remote"


def test_no_keywords_passes_all():
    config = MatchConfig()
    result = filter_postings([_posting("Anything")], config)
    assert len(result) == 1


def test_case_insensitive():
    config = MatchConfig(keywords=["PYTHON"], case_sensitive=False)
    result = filter_postings([_posting("Python Developer")], config)
    assert len(result) == 1
