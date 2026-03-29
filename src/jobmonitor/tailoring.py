from __future__ import annotations

import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path

import anthropic

from jobmonitor.config import TailoringConfig
from jobmonitor.scraper.base import JobPosting

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TailoredApplication:
    posting: JobPosting
    resume: str
    cover_letter: str
    resume_path: Path
    cover_letter_path: Path


def load_profile(config: TailoringConfig) -> tuple[str, str]:
    """Load the base resume and projects portfolio."""
    resume_path = Path(config.resume_path)
    projects_path = Path(config.projects_path)

    if not resume_path.exists():
        raise FileNotFoundError(f"Resume not found: {resume_path}")
    if not projects_path.exists():
        raise FileNotFoundError(f"Projects file not found: {projects_path}")

    resume_text = resume_path.read_text()

    with open(projects_path, "rb") as f:
        projects_data = tomllib.load(f)

    # Format projects into readable text
    projects_text = _format_projects(projects_data.get("projects", []))

    return resume_text, projects_text


def _format_projects(projects: list[dict]) -> str:
    sections = []
    for p in projects:
        lines = [f"### {p['name']}"]
        lines.append(p.get("description", ""))
        techs = p.get("technologies", [])
        if techs:
            lines.append(f"**Technologies:** {', '.join(techs)}")
        for h in p.get("highlights", []):
            lines.append(f"- {h}")
        url = p.get("url")
        if url:
            lines.append(f"**Link:** {url}")
        sections.append("\n".join(lines))
    return "\n\n".join(sections)


def tailor_application(
    posting: JobPosting,
    config: TailoringConfig,
) -> TailoredApplication:
    """Generate a tailored resume and cover letter for a job posting."""
    resume_text, projects_text = load_profile(config)
    client = anthropic.Anthropic(api_key=config.api_key)

    tailored_resume = _generate_resume(
        client, config.model, resume_text, projects_text, posting
    )
    cover_letter = _generate_cover_letter(
        client, config.model, resume_text, projects_text, posting
    )

    # Save to output directory
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"{posting.company}_{posting.title}".replace(" ", "_").replace("/", "-")[:80]

    resume_path = output_dir / f"{safe_name}_resume.md"
    cover_letter_path = output_dir / f"{safe_name}_cover_letter.md"

    resume_path.write_text(tailored_resume)
    cover_letter_path.write_text(cover_letter)

    logger.info(f"Tailored application saved for {posting.company} - {posting.title}")

    return TailoredApplication(
        posting=posting,
        resume=tailored_resume,
        cover_letter=cover_letter,
        resume_path=resume_path,
        cover_letter_path=cover_letter_path,
    )


def _generate_resume(
    client: anthropic.Anthropic,
    model: str,
    base_resume: str,
    projects: str,
    posting: JobPosting,
) -> str:
    job_description = posting.description or f"{posting.title} at {posting.company}"
    location_info = f"\nLocation: {posting.location}" if posting.location else ""

    message = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": f"""Tailor the following resume for this specific job posting. Select and emphasize the most relevant projects from the portfolio that align with the job requirements. Adjust bullet points to highlight relevant skills and experience.

## Job Posting
**Company:** {posting.company}
**Position:** {posting.title}{location_info}
**URL:** {posting.url}
**Description:** {job_description}

## Base Resume
{base_resume}

## Portfolio Projects (select the most relevant ones to include)
{projects}

## Instructions
- Output ONLY the tailored resume in clean Markdown format
- Select 2-3 most relevant projects from the portfolio to include in the Projects section
- Reword bullet points to emphasize skills matching the job description
- Keep the same overall structure and formatting
- Do NOT fabricate any experience, skills, or achievements — only reframe existing ones
- Keep it to one page worth of content""",
            }
        ],
    )

    return message.content[0].text


def _generate_cover_letter(
    client: anthropic.Anthropic,
    model: str,
    base_resume: str,
    projects: str,
    posting: JobPosting,
) -> str:
    job_description = posting.description or f"{posting.title} at {posting.company}"
    location_info = f"\nLocation: {posting.location}" if posting.location else ""

    message = client.messages.create(
        model=model,
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": f"""Write a professional cover letter for this job posting based on my resume and portfolio.

## Job Posting
**Company:** {posting.company}
**Position:** {posting.title}{location_info}
**URL:** {posting.url}
**Description:** {job_description}

## My Resume
{base_resume}

## My Portfolio Projects
{projects}

## Instructions
- Output ONLY the cover letter text (no extra commentary)
- Address it to "Hiring Manager" at {posting.company}
- Keep it concise — 3-4 paragraphs max
- Highlight 1-2 specific projects that are most relevant to the role
- Show enthusiasm for the company and role specifically
- Do NOT fabricate any experience or achievements — only reference what's in the resume/portfolio
- Use a professional but personable tone
- End with a clear call to action""",
            }
        ],
    )

    return message.content[0].text


def tailor_applications(
    postings: list[JobPosting],
    config: TailoringConfig,
) -> list[TailoredApplication]:
    """Generate tailored applications for a batch of postings."""
    if not config.enabled:
        return []

    if not config.api_key:
        logger.warning("ANTHROPIC_API_KEY not set — skipping resume tailoring")
        return []

    applications = []
    for posting in postings:
        try:
            app = tailor_application(posting, config)
            applications.append(app)
        except Exception:
            logger.exception(
                f"Failed to tailor application for {posting.company} - {posting.title}"
            )
    return applications
