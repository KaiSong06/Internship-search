# JobMonitor

CLI agent that monitors company career pages from a Notion database and sends email notifications when matching job postings are found.

## Setup

### Prerequisites
- Python 3.11+
- A Notion integration with access to your database
- Gmail account with an [app password](https://support.google.com/accounts/answer/185833) (or another SMTP provider)

### 1. Install

```bash
pip install -e .
```

### 2. Create your Notion database

Create a Notion database with these columns:

| Property      | Type   | Description                                    |
|---------------|--------|------------------------------------------------|
| Company Name  | Title  | Company name                                   |
| Career URL    | URL    | Link to the company's careers/jobs page         |
| ATS Type      | Select | Optional: `greenhouse`, `lever`, or `generic`   |

Then [create a Notion integration](https://www.notion.so/my-integrations) and share the database with it.

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your Notion API key, database ID, and SMTP credentials
```

### 4. Configure matching criteria

Edit `config.toml` to set your keywords, locations, and schedule:

```toml
[matching]
keywords = ["software engineer", "backend", "python", "intern"]
exclude_keywords = ["senior", "staff", "principal"]
locations = ["San Francisco", "Remote", "New York"]
```

## Usage

```bash
# Run a single scan (good for testing your setup)
jobmonitor run

# Start the scheduled daemon (runs hourly 8am-6pm Mon-Fri)
jobmonitor start

# List companies from your Notion database
jobmonitor companies

# View recently seen postings
jobmonitor history

# Show current config (secrets redacted)
jobmonitor config

# Clear seen postings database
jobmonitor clear
```

### Options

```bash
jobmonitor -c /path/to/config.toml run    # Custom config path
jobmonitor -v start                         # Verbose/debug logging
```

## How it works

1. Fetches company names and career URLs from your Notion database
2. Scrapes each career page (auto-detects Greenhouse and Lever ATS platforms)
3. Filters postings against your keyword/location criteria
4. Deduplicates against previously seen postings (SQLite)
5. Sends an HTML email digest of new matches

## Supported career page formats

- **Greenhouse** (auto-detected from URL) - uses JSON API
- **Lever** (auto-detected from URL) - uses JSON API
- **Generic HTML** - fallback scraper using BeautifulSoup
