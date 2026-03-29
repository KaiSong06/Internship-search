import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from jobmonitor.config import TailoringConfig
from jobmonitor.scraper.base import JobPosting
from jobmonitor.tailoring import (
    TailoredApplication,
    _format_projects,
    load_profile,
    tailor_applications,
)


def _make_config(tmp_dir: str) -> TailoringConfig:
    resume_path = Path(tmp_dir) / "resume.md"
    resume_path.write_text("# John Doe\n## Skills\n- Python\n- JavaScript")

    projects_path = Path(tmp_dir) / "projects.toml"
    projects_path.write_text(
        '[[projects]]\nname = "Test Project"\n'
        'description = "A test project"\n'
        'technologies = ["Python"]\n'
        'highlights = ["Built something cool"]\n'
    )

    return TailoringConfig(
        enabled=True,
        api_key="test-key",
        model="claude-sonnet-4-20250514",
        resume_path=str(resume_path),
        projects_path=str(projects_path),
        output_dir=str(Path(tmp_dir) / "output"),
    )


def _posting() -> JobPosting:
    return JobPosting(
        company="TestCo",
        title="Software Engineer",
        url="https://example.com/jobs/swe",
        description="Looking for a Python developer",
    )


def test_load_profile():
    with tempfile.TemporaryDirectory() as tmp:
        config = _make_config(tmp)
        resume, projects = load_profile(config)
        assert "John Doe" in resume
        assert "Test Project" in projects


def test_format_projects():
    projects = [
        {
            "name": "My App",
            "description": "A cool app",
            "technologies": ["Python", "React"],
            "highlights": ["Built the backend", "Deployed to AWS"],
            "url": "https://github.com/test/app",
        }
    ]
    text = _format_projects(projects)
    assert "My App" in text
    assert "Python, React" in text
    assert "Built the backend" in text


def test_tailor_applications_disabled():
    config = TailoringConfig(enabled=False, api_key="key")
    result = tailor_applications([_posting()], config)
    assert result == []


def test_tailor_applications_no_api_key():
    config = TailoringConfig(enabled=True, api_key="")
    result = tailor_applications([_posting()], config)
    assert result == []


@patch("jobmonitor.tailoring.anthropic")
def test_tailor_application_calls_api(mock_anthropic):
    with tempfile.TemporaryDirectory() as tmp:
        config = _make_config(tmp)
        posting = _posting()

        # Mock the Anthropic client
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Generated content")]
        mock_client.messages.create.return_value = mock_response

        from jobmonitor.tailoring import tailor_application

        app = tailor_application(posting, config)

        assert isinstance(app, TailoredApplication)
        assert app.resume == "Generated content"
        assert app.cover_letter == "Generated content"
        assert app.resume_path.exists()
        assert app.cover_letter_path.exists()
        assert mock_client.messages.create.call_count == 2
