"""Data models for the Job Match Agent."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RawJobPosting:
    """A job posting scraped from a source."""

    id: str  # Hash of URL
    title: str
    company: str
    location: str
    remote: bool
    skills: list[str]
    seniority: str  # junior, mid, senior, lead, staff
    salary_range: str | None
    description: str
    apply_url: str
    source: str
    posted_date: datetime | None = None


@dataclass
class ParsedResume:
    """Structured representation of the user's resume."""

    skills: list[str]
    experience_years: int
    education: list[str]
    past_titles: list[str]
    preferred_roles: list[str]
    location: str
    remote_preference: bool
    summary: str


@dataclass
class RankedJob:
    """A job posting with match score and explanation."""

    job: RawJobPosting
    score: int  # 0-100
    explanation: str  # Why this is a good match
    rank: int


@dataclass
class JobFilters:
    """Filters to apply when scraping and pre-filtering jobs."""

    keywords: list[str] = field(default_factory=list)
    location_preferences: list[str] = field(default_factory=list)
    remote_only: bool = False
    min_seniority: str = "mid"
    exclude_keywords: list[str] = field(default_factory=list)


@dataclass
class SourceConfig:
    """Configuration for a single job source."""

    name: str
    enabled: bool = True
    url: str | None = None  # For custom RSS sources


@dataclass
class AgentConfig:
    """Top-level configuration for the agent."""

    sources: list[SourceConfig]
    filters: JobFilters
    resume_path: str
    resume_format: str
    email_recipient: str
    email_sender: str
    ses_region: str
    top_n: int = 8
    min_score_threshold: int = 40
    model_id: str = "anthropic.claude-sonnet-4-20250514"
    schedule_cron: str = "0 7 * * *"
    timezone: str = "UTC"
    aws_region: str = "us-east-1"
    dynamodb_table: str = "job-match-agent-dedup"
    s3_bucket: str = "job-match-agent-data"
