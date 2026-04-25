## 📰 Perspectives — News Intelligence Platform Plan

Ingest news from multiple outlets, cluster articles into single story events, and use Claude to generate neutral summaries + framing analysis showing how the political spectrum covers the same event.

**Editorial principle:** Claude synthesizes. Outlets report. Claude is never the source of factual claims — it only structures what the articles say.

---

### 🏗️ Architecture

```
Frontend (React + Tailwind + Vite)
        ↕ fetch via api/client.js
Backend (FastAPI)
    ├── [startup]                       → Load CSVs, start APScheduler ingest loop
    ├── /                               → Health check
    ├── /stories                        → List stories sorted by trending_score
    ├── /stories/{id}                   → Story metadata
    ├── /stories/{id}/articles          → Articles joined with sources (incl. bias_label)
    ├── /stories/{id}/summary           → GET cached summary (404 if missing)
    ├── /stories/{id}/summary           → POST generate via Claude (cached forever unless ?force=true)
    └── /admin/ingest                   → Manually trigger ingest + cluster cycle
        ↕
    Services
    ├── ingestion.py                    → RSS fetch + URL-dedup
    ├── clustering.py                   → TF-IDF + cosine similarity (batch, post-ingest)
    └── claude.py                       → ALL Anthropic API calls live here
        ↕
    CSV "database" via csv_store.py (threading.Lock for safety)
```

---

### 📁 File Structure

```
perspectives/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, scheduler bootstrap
│   │   ├── models.py                  # Pydantic schemas (Story, Article, Summary, etc.)
│   │   ├── csv_store.py               # ONLY place that touches CSVs (locked)
│   │   ├── routes/
│   │   │   ├── stories.py             # /stories endpoints
│   │   │   ├── articles.py            # /stories/{id}/articles
│   │   │   └── summaries.py           # GET + POST /stories/{id}/summary
│   │   └── services/
│   │       ├── ingestion.py           # feedparser + httpx, URL dedup
│   │       ├── clustering.py          # TF-IDF cluster engine
│   │       └── claude.py              # ONLY place that calls Anthropic
│   ├── data/
│   │   ├── stories.csv
│   │   ├── articles.csv
│   │   ├── sources.csv                # Static — manually curated, never overwritten
│   │   └── summaries.csv
│   ├── requirements.txt
│   └── .env                           # ANTHROPIC_API_KEY, threshold/window vars
└── frontend/
    ├── src/
    │   ├── pages/
    │   │   ├── Home.jsx               # Trending stories grid
    │   │   └── Story.jsx              # Single story w/ summary + perspective split
    │   ├── components/
    │   │   ├── StoryCard.jsx
    │   │   ├── SummaryBox.jsx         # "AI-Synthesized Context" badge required
    │   │   ├── PerspectiveSplit.jsx   # Left / Center / Right columns
    │   │   ├── SourcePanel.jsx
    │   │   └── BiasBar.jsx
    │   ├── api/
    │   │   └── client.js              # ALL fetch calls — no inline fetch elsewhere
    │   └── hooks/
    │       ├── useStories.js
    │       └── useStory.js
    └── vite.config.js                 # Proxies /api/* → localhost:8000
```

---

### ⚙️ Backend Endpoints

| Method | Path | Does |
| --- | --- | --- |
| GET | `/` | Health check |
| GET | `/stories` | List stories, sorted by trending_score desc. Query: `category`, `limit` (default 20) |
| GET | `/stories/{id}` | Single story. 404 if not found |
| GET | `/stories/{id}/articles` | Articles joined w/ sources.csv, includes `bias_label` per row |
| GET | `/stories/{id}/summary` | Cached summary. 404 if not yet generated |
| POST | `/stories/{id}/summary` | Claude generates summary. Returns cache hit unless `?force=true` |
| POST | `/admin/ingest` | Manually trigger ingest + cluster (dev use) |

---

### 🗂️ CSV Schemas

**`stories.csv`** — clustered story events

```
story_id, title, category, trending_score, source_count, created_at
uuid-1, "Fed holds rates steady", Economy, 14, 7, 2026-04-24T13:00:00Z
```

**`articles.csv`** — individual articles, FK to stories

```
article_id, story_id, source_id, headline, url, snippet, published_at
uuid-2, uuid-1, src-nyt, "Fed Holds...", https://..., "...", 2026-04-24T12:30:00Z
```
- `url` is the dedup key — never insert duplicates
- `snippet` truncated to 300 chars at ingest time
- `story_id` is null until clustering assigns it

**`sources.csv`** — static, manually curated (NEVER overwritten programmatically)

```
source_id, name, bias_label, rss_url, logo_url
src-nyt, "New York Times", LEFT, https://..., https://...
```
- `bias_label` ∈ `LEFT | CENTER | RIGHT`

**`summaries.csv`** — Claude output, 1:1 with stories

```
story_id, what_happened, why_it_matters, stakeholders, framing_left, framing_center, framing_right, generated_at
```
- `stakeholders` is a JSON string: `[{name, role, position}]`
- `generated_at` used to detect stale summaries

---

### 🧠 Pipeline Strategy (Three Stages)

### Stage 1: Ingestion (every `INGEST_INTERVAL_MINUTES`, default 60)

APScheduler loop fetches each `rss_url` from sources.csv via feedparser + httpx, truncates snippets to 300 chars, dedups by URL, writes new rows to articles.csv with `story_id = null`.

### Stage 2: Clustering (batch, after every ingest)

**Critical execution order: ingest ALL sources first, THEN cluster in one batch. Never cluster article-by-article.**

```python
# TF-IDF on headline + " " + snippet, cosine similarity
# Articles outside CLUSTER_TIME_WINDOW_HOURS never cluster with older stories
# Articles above CLUSTER_SIMILARITY_THRESHOLD join an existing cluster

CLUSTER_SIMILARITY_THRESHOLD = 0.40   # tunable via env
CLUSTER_TIME_WINDOW_HOURS    = 72     # tunable via env
```

Then recalculate trending_score for every story:

```python
recency_multiplier = 1.0 if age_hours < 6 else (0.7 if age_hours < 24 else 0.3)
trending_score = source_count * recency_multiplier
```

### Stage 3: Summarization (lazy, on-demand)

Claude is called **once per story cluster**, only when a user opens the story page and no cached summary exists. Never per article, never per page load. Cached forever in summaries.csv unless `?force=true`.

### Safe JSON Parsing (Claude responses)

```python
def safe_parse_summary(response_text):
    # Strip markdown fences
    cleaned = response_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            data = json.loads(cleaned[start:end])
        else:
            raise ValueError("Could not parse Claude response")
    # Validate via Pydantic — partial summaries are NEVER written to CSV
    return SummarySchema(**data)
```

---

### 🤖 Claude Integration (only in `services/claude.py`)

### System prompt (fixed, never changed per-request)

```
You are a neutral political analyst for an objective news intelligence platform.
Your role is strictly to synthesize factual information — never to editorialize or take positions.
Clearly separate verified facts from interpretations.
Never use loaded, inflammatory, or politically coded language.
Return only valid JSON matching the exact schema requested.
```

### User prompt structure

Articles are passed in as `SOURCE / BIAS / HEADLINE / SNIPPET` blocks. Claude returns a JSON object with exactly these six keys:

- `what_happened` — 2–3 sentence factual summary
- `why_it_matters` — 1–2 sentence significance
- `stakeholders` — array of `{name, role, position}`
- `framing_left` — 2–3 bullet points (newline-separated text)
- `framing_center` — 1–2 bullet points
- `framing_right` — 2–3 bullet points

**Hard rule in prompt:** framing fields are DESCRIPTIVE ("Left sources emphasize X"), never EVALUATIVE ("Left sources are wrong"). Never indicate which framing is more accurate.

---

### 🔒 Thread Safety

CSV files are shared between the APScheduler thread and live HTTP handlers. **All** reads/writes go through `csv_store.py`, which wraps pandas in a `threading.Lock()`.

**Never call `pd.read_csv()` or `df.to_csv()` directly outside of `csv_store.py`.** This is non-negotiable — concurrent writes will silently corrupt the data.

---

### 🖥️ UI Flow

```
Home Page (default landing)
  └── Trending stories grid (StoryCard) sorted by trending_score
        ↓
  Click a story → Story Page
        ↓
  Story page load sequence (sequential, render as available):
  1. GET /stories/{id}            → render headline + metadata immediately
  2. GET /stories/{id}/articles   → render SourcePanel + BiasBar
  3. GET /stories/{id}/summary
       ├── 200 → render SummaryBox + PerspectiveSplit
       └── 404 → POST to generate, poll GET every 3s (max 5 retries)
```

Loading state is a status enum (`idle | loading | ready | error`), never boolean flags. SummaryBox uses skeleton cards during loading, never spinners or blank space.

---

### 🎨 Story Page Display

```
┌────────────────────────────────────────────────────┐
│ Politics · Trending #3 · 7 sources                 │
│                                                    │
│ Fed holds rates steady amid mixed signals          │
│                                                    │
│ ┌──────────────────────────────────────────────┐   │
│ │ ⚙ AI-Synthesized Context                    │   │
│ │                                              │   │
│ │ What happened: ...                           │   │
│ │ Why it matters: ...                          │   │
│ │ Stakeholders: Powell, Yellen, ...            │   │
│ └──────────────────────────────────────────────┘   │
│                                                    │
│ Bias bar: [▓▓▓░░░░░░] LEFT 3 · CTR 2 · RIGHT 2    │
│                                                    │
│ ┌─── LEFT ────┬── CENTER ──┬── RIGHT ─────┐        │
│ │ • framing   │ • framing  │ • framing    │        │
│ │ • framing   │            │ • framing    │        │
│ └─────────────┴────────────┴──────────────┘        │
│                                                    │
│ Sources panel: NYT · WaPo · WSJ · Fox · ...        │
└────────────────────────────────────────────────────┘
```

**PerspectiveSplit rule:** if `framing_center` is empty, hide the center column entirely — never render an empty column. Always symmetric.

**Bias label colors:**

| Lean | Color | Hex |
| --- | --- | --- |
| LEFT (Progressive) | Blue | `#2563EB` |
| CENTER | Neutral gray | `#6B7280` |
| RIGHT (Conservative) | Red | `#DC2626` |

---

### 🎨 Design System

**Fonts:** Newsreader (headlines, pull quotes) + Public Sans (body, UI, metadata) via Google Fonts.

**Tokens:**

| Token | Value |
| --- | --- |
| Background | `#F7F9FB` (paper white) |
| Primary text | `#191C1E` |
| Border | `#E0E3E5` |
| Border radius | `4px` (never sharp, never pill) |
| Card style | `1px solid #E0E3E5`, no box-shadow |

Depth comes from background color difference, **not** elevation/shadow. The "AI-Synthesized Context" badge is mandatory on every Claude-generated section — it signals synthesis, not direct quotation.

---

### 🚀 Build Order

| Phase | Task |
| --- | --- |
| **0:00–0:20** | FastAPI scaffold + CORS + `csv_store.py` with lock + Pydantic models |
| **0:20–0:50** | `ingestion.py` — feedparser RSS fetch + URL dedup → articles.csv |
| **0:50–1:30** | `clustering.py` — TF-IDF + cosine, batch run, trending_score recalc |
| **1:30–2:10** | `claude.py` summarizer + `safe_parse_summary` + Pydantic validation |
| **2:10–2:30** | All routes (`stories`, `articles`, `summaries`) + `/admin/ingest` |
| **2:30–2:50** | APScheduler bootstrap on startup |
| **2:50–3:20** | React scaffold + Vite + Tailwind + `api/client.js` + Google Fonts |
| **3:20–3:50** | Home page + StoryCard grid |
| **3:50–4:30** | Story page load sequence + SummaryBox + skeletons |
| **4:30–5:00** | PerspectiveSplit + BiasBar + SourcePanel |
| **5:00–5:20** | Polish: badges, typography pass, error states |
| **5:20–5:30** | End-to-end smoke test |

---

### 🛠️ Full Tech Stack

### Frontend
- **React 18** + **Vite**
- **TailwindCSS**
- **React Router**
- Custom hooks (`useStories`, `useStory`)
- All fetch in `api/client.js` (no inline fetches)

### Backend
- **Python 3.11+**
- **FastAPI** + **Uvicorn** + **Pydantic**
- **pandas** (CSV via `csv_store.py` only)
- **feedparser** + **httpx** (RSS ingest)
- **scikit-learn** (TF-IDF + cosine)
- **APScheduler** (background ingest loop)
- **Anthropic SDK** (`claude-sonnet-4-20250514`)

### Storage
- CSVs only: `stories.csv`, `articles.csv`, `sources.csv`, `summaries.csv`
- No database

---

### 🎯 Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Claude returns malformed JSON | `safe_parse_summary()` strips fences + bracket extraction fallback |
| Partial summary written to CSV | Pydantic validation BEFORE write — raise HTTP 500 instead of partial write |
| Concurrent CSV writes from scheduler + handler | `threading.Lock()` in `csv_store.py`, enforced by code review |
| Claude appears to editorialize | System prompt + framing rule (descriptive, not evaluative) |
| Duplicate articles from RSS re-fetch | URL is dedup key in `articles.csv` |
| Old articles cluster with new ones | `CLUSTER_TIME_WINDOW_HOURS` hard cutoff |
| Sources.csv accidentally overwritten | Documented as read-only; never touched by ingest/cluster code |
| Claude called too often (cost) | Lazy generation + permanent cache; only `?force=true` regenerates |

---

### 🔧 BACKEND CHECKLIST

### Phase 1 — Setup *(think)*
- [x] Create folder structure
- [x] `requirements.txt`: fastapi, uvicorn, pydantic, pandas, feedparser, httpx, scikit-learn, apscheduler, anthropic
- [x] `.env` with `ANTHROPIC_API_KEY`, `CLUSTER_SIMILARITY_THRESHOLD`, `CLUSTER_TIME_WINDOW_HOURS`, `INGEST_INTERVAL_MINUTES`, `DATA_DIR`
- [x] `main.py` with FastAPI app + CORS + `/` health check

### Phase 2 — Storage Layer *(think hard)*
- [x] `csv_store.py` with `threading.Lock()` *(think hard)* ← thread safety foundation
- [x] `read_stories()`, `read_articles()`, `read_sources()`, `read_summaries()`
- [x] `append_articles(rows)`, `upsert_story(row)`, `write_summary(row)`
- [x] `assign_story_id(article_id, story_id)` for clustering output
- [x] **Verify nothing else in codebase calls pd.read_csv / df.to_csv** *(think hard)*

### Phase 3 — Models *(think)*
- [x] Pydantic models: `Story`, `Article`, `Source`, `Summary`, `Stakeholder`
- [x] `SummarySchema` with all six required keys for Claude output validation

### Phase 4 — Ingestion *(think hard)*
- [x] `ingestion.py` with `fetch_source(source_row)` using feedparser + httpx
- [x] Truncate snippet to 300 chars
- [x] URL dedup against existing articles.csv *(think hard)*
- [x] `run_ingest_cycle()` — iterate all sources, batch append new articles

### Phase 5 — Clustering *(ultrathink)*
- [x] `clustering.py` with TF-IDF on `headline + " " + snippet`
- [x] Cosine similarity comparison *(think hard)*
- [x] Time window filter — `CLUSTER_TIME_WINDOW_HOURS` *(think hard)*
- [x] Threshold check — `CLUSTER_SIMILARITY_THRESHOLD` *(think hard)*
- [x] Assign story_id to articles, create new stories when no cluster matches *(ultrathink)*
- [x] Recalculate `trending_score` for all stories using recency_multiplier *(think hard)*
- [x] **Batch only — never call from inside ingestion loop** *(think hard)*

### Phase 6 — Claude Service *(ultrathink)*
- [x] `claude.py` with Anthropic client
- [x] Fixed system prompt as constant *(think)*
- [x] `build_user_prompt(articles)` formatter *(think hard)*
- [x] `summarize_story(story_id)` — fetches articles, calls Claude, parses, validates, writes *(ultrathink)*
- [x] `safe_parse_summary()` — strip fences + bracket extraction *(think hard)*
- [x] Pydantic validation before CSV write — raise 500 on partial *(think hard)*
- [x] Cache check at top of function — return existing unless force=True *(think hard)*

### Phase 7 — Routes *(think hard)*
- [x] `routes/stories.py` — GET list (with category, limit), GET by id
- [x] `routes/articles.py` — GET articles for story, joined with sources for bias_label *(think hard)*
- [x] `routes/summaries.py` — GET cached, POST generate (with `?force=true` query) *(think hard)*
- [x] `/admin/ingest` route triggers ingest + cluster manually

### Phase 8 — Scheduler *(think hard)*
- [x] APScheduler bootstrap in `main.py` startup hook *(think hard)*
- [x] Job: `run_ingest_cycle()` then `run_clustering()` every `INGEST_INTERVAL_MINUTES`
- [x] Use named `logging` loggers, not print statements *(think)*

---

### 🎨 FRONTEND CHECKLIST

### Phase 9 — Setup *(think)*
- [x] Vite + React 18 + Tailwind + React Router
- [x] Google Fonts: Newsreader + Public Sans in `index.html`
- [x] `vite.config.js` proxy `/api/*` → `http://localhost:8000`
- [x] Tailwind config with design tokens (background, text, border, lean colors)

### Phase 10 — API Client *(think hard)*
- [x] `src/api/client.js` with all fetch calls *(think hard)*
- [x] Functions: `getStories`, `getStory`, `getArticles`, `getSummary`, `generateSummary`
- [x] **No inline fetch() anywhere else in the codebase** *(think hard)*

### Phase 11 — Hooks *(think)*
- [x] `useStories` — list with status enum (`idle | loading | ready | error`)
- [x] `useStory` — sequential fetch (story → articles → summary)
- [x] Polling logic for summary generation (3s interval, max 5 retries)

### Phase 12 — Home Page *(think hard)*
- [ ] `Home.jsx` — fetch stories, render grid
- [ ] `StoryCard.jsx` — title, category, source count, trending score
- [ ] Category filter (Politics, Economy, World, Tech, Science)
- [ ] Empty state + error state

### Phase 13 — Story Page *(ultrathink)*
- [ ] `Story.jsx` with sequential load sequence *(ultrathink)*
- [ ] Render headline + metadata as soon as story metadata arrives
- [ ] `SourcePanel.jsx` + `BiasBar.jsx` after articles arrive
- [ ] `SummaryBox.jsx` with skeleton during load *(think hard)*
- [ ] **"AI-Synthesized Context" badge is mandatory** *(think hard)*
- [ ] `PerspectiveSplit.jsx` — left/center/right columns *(think hard)*
- [ ] **Hide center column if `framing_center` empty — never render empty** *(think hard)*

### Phase 14 — Polish *(think)*
- [ ] Skeleton loaders (no spinners)
- [ ] Error toasts for failed requests
- [ ] Mobile responsive layout *(think hard)*
- [ ] Typography pass — Newsreader vs Public Sans usage
- [ ] Verify all border-radius is `4px`, no shadows, no pill shapes

---

### 🚦 Smoke Test *(think hard)*
- [ ] `/admin/ingest` returns success and articles.csv grows *(think)*
- [ ] Clustering assigns story_ids and trending_score recalculates *(think hard)*
- [ ] GET /stories returns sorted-by-trending list *(think)*
- [ ] Open a story → summary auto-generates → cached on second view *(think hard)*
- [ ] `?force=true` regenerates and overwrites *(think hard)*
- [ ] Concurrent ingest + summary request doesn't corrupt CSVs *(think hard)*

---

### 🧭 Golden Rules

1. **Claude synthesizes, outlets report.** Claude is never a factual source — only a structurer of what articles already say.
2. **Cache aggressively.** Claude is called once per story, ever — unless `?force=true`. Re-generation is a bug, not a feature.
3. **Single source of truth for CSVs.** Every read/write goes through `csv_store.py`. No exceptions.
4. **Single source of truth for Claude.** Every Anthropic call goes through `services/claude.py`. No exceptions.
5. **Build the pipeline ugly end-to-end first.** Ingest → cluster → summary → render with zero styling before touching design. An ugly working pipeline beats a beautiful broken one every time.

The three things that actually win this product:

1. **Trustworthy synthesis** — the "AI-Synthesized Context" badge + descriptive-not-evaluative framing
2. **Real-time clustering** — articles from 7 outlets visibly converging on one story
3. **Symmetric perspective split** — the visual moment where the same event reads three different ways