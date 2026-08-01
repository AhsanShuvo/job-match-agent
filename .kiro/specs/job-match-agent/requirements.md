# Requirements: Job Match Agent

## Overview
An autonomous AI agent that runs daily, scrapes software engineering job postings from online sources, compares them against the user's resume, ranks the top matches, and delivers a personalized email report every morning.

## Functional Requirements

### FR-1: Job Scraping
- **FR-1.1**: The agent MUST scrape software engineering job postings from configurable sources (HackerNews "Who's Hiring", RemoteOK, WeWorkRemotely, dev.to jobs, and RSS-based job boards).
- **FR-1.2**: The agent MUST support adding/removing job sources via configuration without code changes.
- **FR-1.3**: The agent MUST extract structured data from each posting: title, company, location, remote/on-site, required skills, seniority level, salary range (if available), and application URL.
- **FR-1.4**: The agent MUST deduplicate job postings across sources and across daily runs (no repeated jobs in consecutive emails).
- **FR-1.5**: The agent MUST filter jobs by configurable criteria: keywords, location preferences, remote preference, minimum seniority level.

### FR-2: Resume Parsing
- **FR-2.1**: The agent MUST read the user's resume from a configured storage location (S3 bucket or local filesystem).
- **FR-2.2**: The agent MUST support PDF and Markdown resume formats.
- **FR-2.3**: The agent MUST extract key information: skills, experience years, education, preferred roles, past job titles.
- **FR-2.4**: The agent MUST re-parse the resume on each run to pick up any updates.

### FR-3: Job-Resume Matching & Ranking
- **FR-3.1**: The agent MUST score each job posting against the user's resume using an LLM-based relevance assessment.
- **FR-3.2**: Matching criteria MUST include: skill overlap, seniority fit, location/remote match, industry relevance, and career trajectory alignment.
- **FR-3.3**: The agent MUST rank all matched jobs and select the top 5-10 (configurable) results.
- **FR-3.4**: Each ranked job MUST include a match score (0-100) and a brief explanation of why it's a good fit.

### FR-4: Email Report Generation & Delivery
- **FR-4.1**: The agent MUST generate a formatted HTML email containing the ranked job list.
- **FR-4.2**: Each job entry in the email MUST include: rank, job title, company, location, match score, fit explanation, and direct application link.
- **FR-4.3**: The agent MUST send the email to the configured recipient address via AWS SES or SMTP.
- **FR-4.4**: The email MUST include a summary header (e.g., "Found 47 new jobs, here are your top 8 matches").
- **FR-4.5**: If no suitable jobs are found (all scores below threshold), the agent MUST send a brief "no new matches today" email instead of skipping.

### FR-5: Scheduling & Automation
- **FR-5.1**: The agent MUST run automatically every day at a configurable time (default: 7:00 AM user's timezone).
- **FR-5.2**: Scheduling MUST be implemented via AWS EventBridge (CloudWatch Events) triggering a Lambda or ECS task.
- **FR-5.3**: The agent MUST complete execution within 15 minutes per run.
- **FR-5.4**: Failed runs MUST log errors and send a failure notification to the user.

## Non-Functional Requirements

### NFR-1: Cost Efficiency
- **NFR-1.1**: Daily operational cost SHOULD remain under $2/day for typical usage (5-10 sources, ~100 jobs/day).
- **NFR-1.2**: The agent SHOULD minimize LLM token usage by pre-filtering obvious non-matches before LLM ranking.

### NFR-2: Reliability
- **NFR-2.1**: The agent MUST handle individual source failures gracefully (if one source is down, process the others).
- **NFR-2.2**: The agent MUST implement retry logic for transient failures (network timeouts, rate limits).
- **NFR-2.3**: Job deduplication state MUST persist across runs (DynamoDB or local state file).

### NFR-3: Security
- **NFR-3.1**: Resume data MUST NOT be logged or stored beyond the current execution context.
- **NFR-3.2**: Email credentials and API keys MUST be stored in AWS Secrets Manager or environment variables.
- **NFR-3.3**: The agent MUST use IAM roles for AWS service access (no hardcoded credentials).

### NFR-4: Configurability
- **NFR-4.1**: All user preferences MUST be configurable via a single YAML/JSON config file.
- **NFR-4.2**: Configuration MUST include: job sources, filter criteria, resume location, email settings, schedule, and ranking preferences.
