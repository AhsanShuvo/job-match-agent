# Job Match Agent

An autonomous AI agent that scrapes software engineering job postings daily, matches them against your resume, and emails you the top-ranked opportunities every morning.

## Architecture

```
EventBridge (cron) → Lambda → Scrape Jobs → Deduplicate → Rank with LLM → Email Report
```

**Tech stack:** Python 3.12, Strands Agents SDK, Amazon Bedrock (Claude), AWS Lambda, EventBridge, DynamoDB, SES, CDK.

## Prerequisites

- Python 3.12+
- AWS account with Bedrock access enabled
- AWS CDK CLI (`npm install -g aws-cdk`)
- Verified SES email identity (sender address or domain)

## Quick Start

```bash
# 1. Install dependencies
pip install -e ".[dev,infra]"

# 2. Edit configuration
cp config/agent-config.yaml config/agent-config.local.yaml
# Edit with your preferences, resume path, email address

# 3. Upload your resume to S3
aws s3 cp ~/resume.pdf s3://your-bucket/resume.pdf

# 4. Deploy infrastructure
cd infra
cdk deploy

# 5. Test locally
python -m src.agent --config config/agent-config.local.yaml
```

## Configuration

All settings live in `config/agent-config.yaml`. Key fields:

| Field | Description |
|-------|-------------|
| `sources` | Which job boards to scrape |
| `filters.keywords` | Job title/skill keywords to match |
| `filters.remote_only` | Only include remote positions |
| `resume.path` | S3 path or local path to your resume |
| `email.recipient` | Where to send the daily report |
| `ranking.top_n` | How many jobs to include (default: 8) |
| `schedule.cron` | When to run (default: 7 AM daily) |

## Adding New Job Sources

1. Create a new scraper in `src/scrapers/` implementing the `JobSource` protocol
2. Add the source to `config/agent-config.yaml`
3. The orchestrator picks it up automatically

## Cost

Approximately $0.50-1.00/day for typical usage (5 sources, ~100 jobs/day, 1 email).

## Project Structure

```
src/
├── agent.py          # Main orchestrator
├── config.py         # Config loading
├── models.py         # Data models
├── scrapers/         # Job source scrapers
├── resume/           # Resume parser
├── ranker/           # LLM-based job ranking
├── email/            # Email report generation
└── dedup/            # Job deduplication store
infra/                # AWS CDK infrastructure
config/               # Agent configuration
tests/                # Unit tests
```
