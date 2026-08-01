# Tasks: Job Match Agent

## Task 1: Project Setup & Configuration

- [ ] Initialize Python project with `pyproject.toml` (Python 3.12, project metadata, dependencies)
- [ ] Create `requirements.txt` with core dependencies: `strands-agents`, `boto3`, `requests`, `beautifulsoup4`, `pymupdf`, `pyyaml`, `jinja2`
- [ ] Create project folder structure (`src/`, `src/scrapers/`, `src/resume/`, `src/ranker/`, `src/email/`, `src/dedup/`, `infra/`, `tests/`, `config/`)
- [ ] Create `src/models.py` with data classes: `RawJobPosting`, `ParsedResume`, `RankedJob`, `AgentConfig`, `JobFilters`, `SourceConfig`
- [ ] Create `src/config.py` to load and validate `config/agent-config.yaml`
- [ ] Create `config/agent-config.yaml` with sample configuration (sources list, filters, email settings, schedule, resume path)
- [ ] Create `README.md` with project overview, setup instructions, and deployment guide

**Requirements addressed:** NFR-4.1, NFR-4.2

---

## Task 2: Job Scraper Module

- [ ] Create `src/scrapers/base.py` with `JobSource` protocol and common utilities (rate limiting, retry decorator, user-agent rotation)
- [ ] Implement `src/scrapers/hackernews.py` — fetch latest "Who's Hiring" thread from HN API, parse individual comments into `RawJobPosting`
- [ ] Implement `src/scrapers/remoteok.py` — fetch from RemoteOK JSON API, map response fields to `RawJobPosting`
- [ ] Implement `src/scrapers/weworkremotely.py` — parse RSS feed, extract job fields into `RawJobPosting`
- [ ] Implement `src/scrapers/devto.py` — use dev.to listings API with `category=jobs`, map to `RawJobPosting`
- [ ] Implement `src/scrapers/rss_generic.py` — configurable RSS scraper that maps feed fields to `RawJobPosting` based on config
- [ ] Create `src/scrapers/__init__.py` with `scrape_all_sources()` function that runs scrapers in parallel (asyncio) and handles individual failures gracefully
- [ ] Write `tests/test_scrapers.py` — unit tests with mocked HTTP responses for each scraper

**Requirements addressed:** FR-1.1, FR-1.2, FR-1.3, FR-1.5, NFR-2.1, NFR-2.2

---

## Task 3: Deduplication Store

- [ ] Create `src/dedup/store.py` with `DedupStore` class using DynamoDB
- [ ] Implement `is_seen(job_id: str) -> bool` — check if job URL hash exists in table
- [ ] Implement `mark_seen(job_ids: list[str]) -> None` — batch write job IDs with TTL (30 days)
- [ ] Implement `filter_new(jobs: list[RawJobPosting]) -> list[RawJobPosting]` — batch check and return only unseen jobs
- [ ] Add local fallback mode using JSON file for development/testing without DynamoDB
- [ ] Write `tests/test_dedup.py` — unit tests with mocked DynamoDB (moto library)

**Requirements addressed:** FR-1.4, NFR-2.3

---

## Task 4: Resume Parser Module

- [ ] Create `src/resume/parser.py` with `ResumeParser` class
- [ ] Implement PDF parsing using `pymupdf` — extract full text from PDF resume
- [ ] Implement Markdown parsing — read and process `.md` resume files
- [ ] Implement LLM-based structured extraction — send resume text to Bedrock, prompt it to return `ParsedResume` fields as JSON
- [ ] Add S3 download support — fetch resume from configured S3 bucket/key
- [ ] Write `tests/test_resume.py` — unit tests with sample PDF and Markdown resumes

**Requirements addressed:** FR-2.1, FR-2.2, FR-2.3, FR-2.4

---

## Task 5: Job Ranker Module

- [ ] Create `src/ranker/ranker.py` with `JobRanker` class
- [ ] Implement pre-filter phase — eliminate jobs that don't match hard filters (wrong location, wrong seniority, missing required skills)
- [ ] Implement LLM ranking phase — batch 5-10 jobs per prompt, ask model to score each 0-100 with explanation
- [ ] Design ranking prompt template — include resume summary, job details, scoring criteria (skill overlap, seniority fit, location match, career alignment)
- [ ] Implement result parsing — extract scores and explanations from LLM response, sort descending
- [ ] Add configurable `min_score_threshold` — exclude jobs below threshold from final results
- [ ] Write `tests/test_ranker.py` — unit tests with mocked Bedrock responses

**Requirements addressed:** FR-3.1, FR-3.2, FR-3.3, FR-3.4, NFR-1.2

---

## Task 6: Email Report Generator

- [ ] Create `src/email/templates/report.html` — Jinja2 HTML template with inline CSS, responsive layout, job cards with score bars
- [ ] Create `src/email/generator.py` with `EmailReport` class
- [ ] Implement `generate(ranked_jobs, summary_stats) -> str` — render HTML template with job data
- [ ] Implement `send(html_body, recipient, sender) -> None` — send via AWS SES (boto3)
- [ ] Implement "no matches" email variant — brief message when no jobs meet threshold
- [ ] Implement failure notification email — send error summary if agent run fails
- [ ] Write `tests/test_email.py` — unit tests verifying HTML output and SES call parameters

**Requirements addressed:** FR-4.1, FR-4.2, FR-4.3, FR-4.4, FR-4.5, FR-5.4

---

## Task 7: Agent Orchestrator

- [ ] Create `src/agent.py` with main `run_agent(config)` async function
- [ ] Wire together: config loading → resume parsing → scraping → dedup → ranking → email → mark seen
- [ ] Add structured logging throughout (job counts at each stage, timing, errors)
- [ ] Add error handling — catch per-stage failures, continue pipeline where possible, report failures
- [ ] Add execution time guard — warn/abort if approaching Lambda timeout
- [ ] Create Lambda handler entry point (`src/handler.py`) that loads config from S3 and calls `run_agent()`
- [ ] Test full pipeline locally with mocked AWS services

**Requirements addressed:** FR-5.3, FR-5.4, NFR-2.1

---

## Task 8: Infrastructure (AWS CDK)

- [ ] Create `infra/app.py` — CDK app entry point
- [ ] Create `infra/stacks/agent_stack.py` with:
  - [ ] DynamoDB table (partition key: `job_id`, TTL on `expires_at` attribute)
  - [ ] S3 bucket for resume storage and config
  - [ ] Lambda function (Python 3.12 runtime, 512MB memory, 15-min timeout, bundled source code)
  - [ ] EventBridge rule (cron expression from config, targets Lambda)
  - [ ] SES email identity (domain or email address verification)
  - [ ] IAM role for Lambda (DynamoDB, S3, SES, Bedrock access)
  - [ ] CloudWatch log group with 14-day retention
- [ ] Add CDK outputs: Lambda function ARN, DynamoDB table name, S3 bucket name
- [ ] Create `cdk.json` with app entry point and context

**Requirements addressed:** FR-5.1, FR-5.2, NFR-3.2, NFR-3.3

---

## Task 9: Configuration & Documentation

- [ ] Finalize `config/agent-config.yaml` with all configurable fields and inline comments explaining each option
- [ ] Create comprehensive `README.md` with: overview, architecture diagram, prerequisites (AWS account, CDK, Python 3.12), setup steps, deployment commands, local development guide, cost breakdown
- [ ] Add `.gitignore` (Python, CDK, IDE files)
- [ ] Add sample resume files (`config/sample-resume.md`) for testing
- [ ] Document how to add new job sources (implement `JobSource` protocol, add to config)

**Requirements addressed:** NFR-4.1, NFR-4.2

---

## Task 10: Testing & Validation

- [ ] Run all unit tests and ensure they pass
- [ ] Test locally with mocked services (moto for DynamoDB/S3/SES, responses for HTTP)
- [ ] Validate CDK synthesizes without errors (`cdk synth`)
- [ ] Test individual scrapers against live endpoints (manual verification)
- [ ] Perform end-to-end local run with a real resume and verify email output HTML looks correct
- [ ] Verify deduplication works across multiple runs (second run skips previously seen jobs)

**Requirements addressed:** All functional and non-functional requirements validated
