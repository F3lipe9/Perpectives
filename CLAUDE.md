# CLAUDE.md — Perspectives News Intelligence Platform

This file is the source of truth for Claude when working in this codebase. Read it fully before making any changes.

---

## Project Overview

**Perspectives** is a news intelligence platform that clusters articles from multiple outlets into single story events, then uses Claude to generate neutral summaries and framing analysis showing how different parts of the political spectrum cover the same event.

**Core editorial principle:** Claude synthesizes. Outlets report. Never let Claude be the source of factual claims — it only processes and structures what the articles say.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, React Router, TailwindCSS |
| Backend | FastAPI, Python 3.11+, Uvicorn, Pydantic |
| AI | Anthropic Claude API (claude-sonnet-4-20250514) |
| Data | CSV files via pandas (no database) |
| Ingestion | feedparser, httpx, APScheduler |
| Clustering | scikit-learn (TF-IDF + cosine similarity) |

---

## Project Structure

```
perspectives/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, startup scheduler
│   │   ├── models.py            # Pydantic schemas
│   │   ├── csv_store.py         # All CSV read/write helpers
│   │   ├── routes/
│   │   │   ├── stories.py       # GET /stories, GET /stories/{id}
│   │   │   ├── articles.py      # GET /stories/{id}/articles
│   │   │   └── summaries.py     # GET + POST /stories/{id}/summary
│   │   └── services/
│   │       ├── ingestion.py     # RSS fetch + dedup
│   │       ├── clustering.py    # TF-IDF cluster engine
│   │       └── claude.py        # All Claude API calls
│   ├── data/
│   │   ├── stories.csv
│   │   ├── articles.csv
│   │   ├── sources.csv          # Static — edit manually, never overwrite programmatically
│   │   └── summaries.csv
│   ├── requirements.txt
│   └── .env                     # ANTHROPIC_API_KEY, NEWS_API_KEY
└── frontend/
    ├── src/
    │   ├── pages/
    │   │   ├── Home.jsx
    │   │   └── Story.jsx
    │   ├── components/
    │   │   ├── StoryCard.jsx
    │   │   ├── SummaryBox.jsx
    │   │   ├── PerspectiveSplit.jsx
    │   │   ├── SourcePanel.jsx
    │   │   └── BiasBar.jsx
    │   ├── api/
    │   │   └── client.js        # All fetch calls — no inline fetch() elsewhere
    │   └── hooks/
    │       ├── useStories.js
    │       └── useStory.js
    └── vite.config.js
```

---

## CSV Schemas

### `stories.csv`
```
story_id, title, category, trending_score, source_count, created_at
```
- `story_id`: UUID v4
- `category`: one of `Politics | Economy | World | Tech | Science`
- `trending_score`: integer, recalculated after each ingest cycle
- `created_at`: ISO 8601 datetime

### `articles.csv`
```
article_id, story_id, source_id, headline, url, snippet, published_at
```
- `article_id`: UUID v4
- `story_id`: FK to stories.csv — null until clustering assigns it
- `snippet`: max 300 characters, truncated at ingest
- `url`: the deduplication key — never insert duplicate URLs

### `sources.csv`
```
source_id, name, bias_label, rss_url, logo_url
```
- `bias_label`: one of `LEFT | CENTER | RIGHT`
- **Do not modify this file programmatically.** It is a manually curated reference table.

### `summaries.csv`
```
story_id, what_happened, why_it_matters, stakeholders, framing_left, framing_center, framing_right, generated_at
```
- `story_id`: one-to-one with stories.csv (PK + FK)
- `stakeholders`: JSON string — array of `{name, role, position}` objects
- `generated_at`: ISO 8601 datetime — used to detect stale summaries

---

## API Routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| GET | `/stories` | List stories, sorted by trending_score desc. Query params: `category`, `limit` (default 20) |
| GET | `/stories/{story_id}` | Single story. 404 if not found |
| GET | `/stories/{story_id}/articles` | Articles for story, joined with sources.csv. Includes `bias_label` per article |
| GET | `/stories/{story_id}/summary` | Summary from summaries.csv. 404 if not yet generated |
| POST | `/stories/{story_id}/summary` | Generate summary via Claude. Returns cached result if already exists. Never re-generates unless `?force=true` |
| POST | `/admin/ingest` | Trigger ingest + cluster cycle manually (dev use) |

---

## Claude Integration

### When Claude runs
Claude is called **once per story cluster**, at summary generation time. It is never called:
- On every page load
- Per individual article
- During ingestion or clustering

Summaries are cached permanently in `summaries.csv`. If a row exists, return it — never regenerate unless `?force=true`.

### System prompt (set in `claude.py`, never changed per-request)
```
You are a neutral political analyst for an objective news intelligence platform.
Your role is strictly to synthesize factual information — never to editorialize or take positions.
Clearly separate verified facts from interpretations.
Never use loaded, inflammatory, or politically coded language.
Return only valid JSON matching the exact schema requested.
```

### User prompt template
```
Here are {n} articles covering the same news event from outlets across the political spectrum:

SOURCE: {source_name} (BIAS: {bias_label})
HEADLINE: {headline}
SNIPPET: {snippet}

[...repeat for each article...]

Return a JSON object with exactly these keys:
- "what_happened": string, 2-3 sentence factual summary of the event
- "why_it_matters": string, 1-2 sentence explanation of significance
- "stakeholders": array of objects with keys "name", "role", "position"
- "framing_left": string, how left-leaning outlets frame this story (2-3 bullet points as newline-separated text)
- "framing_center": string, how centrist outlets frame this story (1-2 bullet points)
- "framing_right": string, how right-leaning outlets frame this story (2-3 bullet points)

CRITICAL: The framing fields are DESCRIPTIVE ("Left sources emphasize X"), never EVALUATIVE ("Left sources are wrong"). Do not indicate which framing is more accurate.
```

### Response handling
- Strip any markdown code fences before `json.loads()`
- Validate all six required keys are present using Pydantic before writing to CSV
- If parsing fails, raise an HTTP 500 — do not write a partial summary to the CSV

---

## Clustering Logic

**Algorithm:** TF-IDF vectorization on `headline + " " + snippet`, cosine similarity comparison.

**Parameters (tunable via env vars):**
- `CLUSTER_SIMILARITY_THRESHOLD`: default `0.40` — articles above this score join an existing cluster
- `CLUSTER_TIME_WINDOW_HOURS`: default `72` — articles outside this window never cluster with older stories, even if similar

**Trending score formula:**
```python
recency_multiplier = 1.0 if age_hours < 6 else (0.7 if age_hours < 24 else 0.3)
trending_score = source_count * recency_multiplier
```

**Execution order (critical):** Ingest ALL sources first, then cluster in batch. Never cluster article-by-article during ingestion.

---

## Thread Safety

CSV files are shared between the APScheduler background thread and live HTTP request handlers. All reads and writes must go through `csv_store.py`, which wraps pandas operations in a `threading.Lock()`.

**Never call `pd.read_csv()` or `df.to_csv()` directly outside of `csv_store.py`.**

---

## Frontend Conventions

- All API calls live in `src/api/client.js`. No inline `fetch()` calls in components or pages.
- Loading states use a status enum: `idle | loading | ready | error` — not boolean flags.
- The `SummaryBox` component shows skeleton cards during loading, never a spinner or blank space.
- The `PerspectiveSplit` component always renders both columns symmetrically. If `framing_center` is empty, hide the center column — never render an empty column.

### Story page load sequence
1. Fetch story metadata — render headline and metadata immediately
2. Fetch articles — render `SourcePanel` and `BiasBar`
3. GET summary — if 200, render `SummaryBox` + `PerspectiveSplit`; if 404, POST to generate, then poll GET every 3s until ready (max 5 retries)

---

## Design System

Fonts: **Newsreader** (headlines, pull quotes) · **Public Sans** (body, UI, metadata)

Load via Google Fonts in `index.html`:
```html
<link href="https://fonts.googleapis.com/css2?family=Newsreader:wght@600&family=Public+Sans:wght@400;500;600&display=swap" rel="stylesheet">
```

Key color values:
- Background: `#F7F9FB` (paper white)
- Primary text: `#191C1E`
- Border: `#E0E3E5`
- Progressive lean accent: `#2563EB` (blue)
- Conservative lean accent: `#DC2626` (red)
- Bias bar neutral: `#6B7280`

All components use `border-radius: 4px` (never sharp corners, never pill-shaped).

Cards use a `1px solid #E0E3E5` border and no box-shadow. Depth is conveyed by background color difference, not elevation.

The "AI-Synthesized Context" badge must be visually present on every Claude-generated section. It signals to users that the content is synthesized, not a direct quote from any outlet.

---

## Environment Variables

```bash
# backend/.env
ANTHROPIC_API_KEY=sk-ant-...
NEWS_API_KEY=...                         # Optional — RSS is the primary ingestion method
CLUSTER_SIMILARITY_THRESHOLD=0.40
CLUSTER_TIME_WINDOW_HOURS=72
DATA_DIR=./data                          # Path to CSV files
INGEST_INTERVAL_MINUTES=60
```

---

## Running Locally

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev                              # Runs on http://localhost:5173
```

The Vite dev server proxies `/api/*` to `http://localhost:8000` — configure this in `vite.config.js`.

---

## What Claude Should Never Do In This Codebase

- Call the Anthropic API outside of `services/claude.py`
- Write directly to CSV files outside of `csv_store.py`
- Add `console.log` or `print` statements for debugging — use Python's `logging` module with named loggers
- Add `any` type annotations in Python — use proper Pydantic models or typed dicts
- Regenerate a summary that already exists in `summaries.csv` unless `?force=true` is explicitly passed
- Return Claude's framing analysis in a way that implies one side is more accurate than the other