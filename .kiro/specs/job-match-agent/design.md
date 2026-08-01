# Design: Job Match Agent

## Architecture Overview

The Job Match Agent follows a pipeline architecture deployed as a serverless application on AWS. It uses Python with the Strands Agents SDK for LLM orchestration, scheduled via EventBridge, and executed in AWS Lambda (or ECS Fargate for longer runs).

```
┌──────────────┐     ┌─────────────────────────────────────────────────┐     ┌──────────┐
│  EventBridge │────▶│              Lambda / ECS Task                   │────▶│  AWS SES │
│  (cron 7AM)  │     │                                                 │     │  (email) │
└──────────────┘     │  ┌─────────┐  ┌────────┐  ┌──────┐  ┌───────┐ │     └──────────┘
                     │  │ Scraper │─▶│ Parser │─▶│Ranker│─▶│Emailer│ │
                     │  └─────────┘  └────────┘  └──────┘  └───────┘ │
                     │       │            │           │                 │
                     │       ▼            ▼           ▼                 │
                     │  ┌─────────┐  ┌────────┐  ┌──────┐             │
                     │  │DynamoDB │  │   S3   │  │Bedrock│             │
                     │  │(dedup)  │  │(resume)│  │(LLM)  │             │
                     │  └─────────┘  └────────┘  └──────┘             │
                     └─────────────────────────────────────────────────┘
```

## Technology Stack

| Component | Technology | Justification |
|-----------|-----------|---------------|
| Runtime | Python 3.12 | Rich ecosystem for scraping (requests, BeautifulSoup), PDF parsing, and Strands SDK |
| Agent Framework | Strands Agents SDK | AWS-native, model-agnostic, clean tool interface |
| LLM | Amazon Bedrock (Claude Sonnet) | Low-latency, no API key management, IAM-based auth |
| Scheduling | AWS EventBridge | Serverless cron, no infrastructure to manage |
| Compute | AWS Lambda (< 15 min) or ECS Fargate | Lambda for cost; Fargate if execution exceeds 15 min |
| Job Dedup Store | DynamoDB | Serverless, pay-per-request, TTL for auto-cleanup |
| Resume Storage | S3 | Durable, versioned, supports PDF and text |
| Email | AWS SES | Cost-effective, reliable, supports HTML emails |
| Config | YAML file in S3 | Easy to edit, version-controlled |
| IaC | AWS CDK (Python) | Consistent deployment, matches runtime language |

## Component Design

### 1. Job Scraper Module (`src/scrapers/`)

Each job source gets its own scraper class implementing a common interface:

```python
class JobSource(Protocol):
    source_name: str
    
    async def fetch_jobs(self, filters: JobFilters) -> list[RawJobPosting]:
        ...
```

**Implemented scrapers:**
- `HackerNewsScraper` — Parses monthly "Who's Hiring" thread via HN API
- `RemoteOKScraper` — Uses RemoteOK JSON API
- `WeWorkRemotelyScraper` — Parses RSS feed
- `DevToJobsScraper` — Uses dev.to API listings endpoint
- `RSSGenericScraper` — Configurable RSS scraper for additional sources

Each scraper returns `RawJobPosting` objects with normalized fields.

### 2. Resume Parser Module (`src/resume/`)

```python
class ResumeParser:
    def parse(self, file_path: str) -> ParsedResume:
        """Supports .pdf and .md files"""
        ...
```

- PDF parsing via `pymupdf` (fast, reliable)
- Markdown parsing via standard text processing
- Returns structured `ParsedResume` with skills, experience, education, etc.
- Uses LLM for extraction of structured data from unstructured resume text

### 3. Job Ranker Module (`src/ranker/`)

```python
class JobRanker:
    def rank(self, jobs: list[RawJobPosting], resume: ParsedResume) -> list[RankedJob]:
        ...
```

**Two-phase ranking:**
1. **Pre-filter** (no LLM cost): Keyword match, location filter, seniority check. Eliminates obvious non-matches.
2. **LLM ranking** (Bedrock): Remaining jobs scored by the model against the resume. Batch processing to minimize API calls (5-10 jobs per prompt).

Output: `RankedJob` with score (0-100), explanation, and all job metadata.

### 4. Email Generator Module (`src/email/`)

```python
class EmailReport:
    def generate(self, ranked_jobs: list[RankedJob], summary_stats: dict) -> str:
        """Returns HTML email body"""
        ...
    
    def send(self, html_body: str, recipient: str) -> None:
        """Sends via SES"""
        ...
```

- HTML template with inline CSS (email client compatibility)
- Responsive design for mobile reading
- Each job card shows: rank, title, company, match score bar, fit explanation, apply button

### 5. Deduplication Store (`src/dedup/`)

```python
class DedupStore:
    def is_seen(self, job_id: str) -> bool: ...
    def mark_seen(self, job_ids: list[str]) -> None: ...
```

- DynamoDB table with job URL hash as partition key
- TTL of 30 days (jobs older than that are no longer relevant)
- Checked before LLM ranking to avoid wasting tokens on already-sent jobs

### 6. Orchestrator (`src/agent.py`)

Main entry point that wires everything together:

```python
async def run_agent(config: AgentConfig):
    # 1. Load config and resume
    resume = resume_parser.parse(config.resume_path)
    
    # 2. Scrape all sources (parallel)
    raw_jobs = await scrape_all_sources(config.sources, config.filters)
    
    # 3. Deduplicate
    new_jobs = dedup_store.filter_new(raw_jobs)
    
    # 4. Rank against resume
    ranked = ranker.rank(new_jobs, resume)
    
    # 5. Generate and send email
    report = email_report.generate(ranked[:config.top_n], stats)
    email_report.send(report, config.email_recipient)
    
    # 6. Mark jobs as seen
    dedup_store.mark_seen([j.id for j in new_jobs])
```

## Data Models

```python
@dataclass
class RawJobPosting:
    id: str                    # Hash of URL
    title: str
    company: str
    location: str
    remote: bool
    skills: list[str]
    seniority: str             # junior, mid, senior, lead, staff
    salary_range: str | None
    description: str
    apply_url: str
    source: str
    posted_date: datetime

@dataclass
class ParsedResume:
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
    job: RawJobPosting
    score: int                 # 0-100
    explanation: str           # Why this is a good match
    rank: int

@dataclass
class AgentConfig:
    sources: list[SourceConfig]
    filters: JobFilters
    resume_path: str
    email_recipient: str
    email_sender: str
    top_n: int                 # Default 8
    schedule_cron: str
    min_score_threshold: int   # Default 40
```

## Project Structure

```
job-match-agent/
├── .kiro/
│   └── specs/
│       └── job-match-agent/
│           ├── requirements.md
│           ├── design.md
│           └── tasks.md
├── src/
│   ├── __init__.py
│   ├── agent.py              # Main orchestrator
│   ├── config.py             # Config loading
│   ├── models.py             # Data models
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base.py           # Protocol/interface
│   │   ├── hackernews.py
│   │   ├── remoteok.py
│   │   ├── weworkremotely.py
│   │   ├── devto.py
│   │   └── rss_generic.py
│   ├── resume/
│   │   ├── __init__.py
│   │   └── parser.py
│   ├── ranker/
│   │   ├── __init__.py
│   │   └── ranker.py
│   ├── email/
│   │   ├── __init__.py
│   │   ├── generator.py
│   │   └── templates/
│   │       └── report.html
│   └── dedup/
│       ├── __init__.py
│       └── store.py
├── infra/
│   ├── app.py                # CDK app entry
│   └── stacks/
│       └── agent_stack.py    # Lambda, EventBridge, DynamoDB, SES
├── config/
│   └── agent-config.yaml     # User configuration
├── tests/
│   ├── test_scrapers.py
│   ├── test_ranker.py
│   └── test_email.py
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Deployment

1. User uploads resume to S3 and edits `config/agent-config.yaml`
2. `cdk deploy` provisions: Lambda function, EventBridge rule, DynamoDB table, SES identity, IAM roles
3. EventBridge triggers Lambda daily at configured time
4. Lambda runs the agent pipeline and sends the email

## Cost Estimate (Daily)

| Service | Estimated Cost |
|---------|---------------|
| Bedrock (Claude Sonnet, ~50K tokens) | ~$0.50 |
| Lambda (5-10 min execution) | ~$0.01 |
| DynamoDB (100 writes/reads) | ~$0.001 |
| SES (1 email) | ~$0.0001 |
| S3 (resume storage) | ~$0.001 |
| **Total** | **~$0.50-1.00/day** |
