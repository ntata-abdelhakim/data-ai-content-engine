# Personal Data & AI Engineering Content Engine

A small open-source Python project that runs daily in GitHub Actions to:
- fetch trending **Data Engineering / AI Engineering** topics,
- pick a **new** topic (no repeats),
- generate a **LinkedIn draft post** + a **long-form technical article outline** in a Master 1 SIIA "learning-in-public" voice,
- save markdown drafts in the repo,
- create a **Typefully draft only** (never auto-publish).

> Built to be simple, transparent, and portfolio-friendly.

## Why this project

As a Master 1 SIIA student targeting Data/AI engineering roles, consistency matters more than perfection. This repo turns daily tech reading into:
1. a short LinkedIn learning note (draft), and
2. a structured article outline I can expand later.

It keeps the workflow **review-first**: the content is generated and drafted, but publishing is manual.

## Architecture

```mermaid
flowchart TD
    A[GitHub Actions Scheduler<br/>daily_draft.yml] --> B[main.py]
    B --> C[fetcher.py<br/>Fetch trend candidates]
    C --> C1[Hacker News API]
    C --> C2[Hugging Face Daily Papers]
    C --> C3[r/dataengineering]

    B --> D[history.json<br/>Dedup covered URLs]
    D --> B

    B --> E[generator.py<br/>LLM API]
    E --> F[LinkedIn Post + Technical Article Outline]

    B --> G[drafts/*.md<br/>Markdown backup]
    B --> H[typefully_client.py<br/>Create Typefully DRAFT only]
    B --> I[history.json updated]
    G --> J[git commit & push]
    I --> J
```

## Project structure

```text
.
├── .github/
│   └── workflows/
│       └── daily_draft.yml      # Daily cloud schedule (GitHub Actions)
├── drafts/                      # Generated markdown drafts
├── .env.example                 # Local env template
├── .gitignore
├── config.py                    # Env/config loading
├── fetcher.py                   # Trend & article fetcher
├── generator.py                 # LLM content generator (LinkedIn + outline)
├── history.json                 # Dedup store (covered URLs + run entries)
├── main.py                      # Orchestration / CLI entrypoint
├── requirements.txt
├── storage.py                   # History + markdown draft persistence
└── typefully_client.py          # Typefully draft-only integration
```

## Features

### 1) Trend & article fetcher (`fetcher.py`)
Fetches top/recent items from:
- Hacker News (top stories, filtered for Data/AI relevance)
- Hugging Face Daily Papers
- r/dataengineering

### 2) Content generator (`generator.py`)
Uses an **OpenAI-compatible Chat Completions API** to generate:
- a short **LinkedIn post** (practical, learning-in-public tone)
- a structured **long-form technical article outline**

The prompt is tuned for a **Master 1 SIIA student** voice targeting Data/AI engineering roles.

### 3) Deduplication + storage
- `history.json` stores covered URLs and metadata for each run
- previously covered URLs are skipped (no repeated topics)
- each run saves a markdown file in `drafts/`

### 4) Typefully draft integration (safe by design)
- creates a **draft** in Typefully via API
- **does not publish** and does not call any publish endpoint
- if Typefully fails, the local draft + history are still saved (so the run remains useful)

### 5) GitHub Actions automation
- scheduled daily run (`cron`)
- supports manual runs (`workflow_dispatch`)
- commits `drafts/` and `history.json` back to the repo

## Setup (local)

### 1. Clone and install

```bash
git clone <your-repo-url>
cd <your-repo-folder>
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
# Windows PowerShell
Copy-Item .env.example .env
```

Required:
- `OPENAI_API_KEY` (or any OpenAI-compatible provider key)
- `TYPEFULLY_API_KEY` (for draft creation)

Optional:
- `OPENAI_BASE_URL` (for Groq/OpenRouter/Together/local gateways)
- `OPENAI_MODEL`
- `TYPEFULLY_SOCIAL_SET_ID` (if omitted, the script uses the first social set)
- `MAX_ITEMS_PER_SOURCE`

## Usage

### Run locally (creates local draft + Typefully draft)

```bash
python main.py
```

### Dry run (no Typefully API call)

```bash
python main.py --dry-run
```

### Debug without LLM (fetch + dedupe + local file only)

```bash
python main.py --dry-run --skip-llm
```

## GitHub Actions setup (cloud)

1. Push this repo to GitHub
2. In your GitHub repo, go to **Settings → Secrets and variables → Actions**
3. Add repository secrets:
   - `OPENAI_API_KEY`
   - `TYPEFULLY_API_KEY`
   - (optional) `OPENAI_MODEL`
   - (optional) `OPENAI_BASE_URL`
   - (optional) `TYPEFULLY_SOCIAL_SET_ID`
4. (Optional) Add repository variable:
   - `MAX_ITEMS_PER_SOURCE` (e.g. `10`)

The workflow file is: `.github/workflows/daily_draft.yml`

### Manual run
GitHub → **Actions** → **Daily Data & AI Content Draft** → **Run workflow**
- `dry_run=true` will skip the Typefully API call (useful for testing)

## Output example (what gets saved)

Each run creates a markdown file like:

```text
drafts/2026-04-10_how-data-contracts-help-pipelines.md
```

The file includes:
- selected source metadata (title, URL, source, score/time)
- generated LinkedIn post draft
- generated long-form technical article outline
- Typefully draft status/response

## Design choices (portfolio notes)

- **Review-first by default**: safe for personal branding and avoids accidental publishing
- **Simple Python modules**: easy to read and extend
- **No heavy framework**: small surface area, fast GitHub Actions runs
- **Dedup via committed `history.json`**: transparent state with no external DB
- **OpenAI-compatible client**: swap providers without rewriting the app

## Ideas for future improvements

- Add RSS sources (e.g. company engineering blogs, newsletters)
- Add scoring/ranking (relevance + novelty + engagement)
- Add a "weekly recap" generator
- Add unit tests for fetcher parsing and dedupe logic
- Add a second mode for X/Threads drafts
- Add a CLI flag to pick a specific source

## Safety / publishing note

This project is intentionally configured for **draft creation only**.
It does **not** auto-publish to LinkedIn or Typefully.

## License

MIT (add a `LICENSE` file if you want to publish it as open source).
