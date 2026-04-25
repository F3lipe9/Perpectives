from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.csv_store import assign_story_id, read_articles, read_stories, upsert_story

LOGGER = logging.getLogger(__name__)
DEFAULT_CLUSTER_SIMILARITY_THRESHOLD = 0.40
DEFAULT_CLUSTER_TIME_WINDOW_HOURS = 72
DEFAULT_STORY_CATEGORY = "World"

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Politics": (
        "president",
        "white house",
        "congress",
        "senate",
        "house",
        "election",
        "campaign",
        "vote",
        "bill",
        "lawmaker",
        "democrat",
        "republican",
        "court",
        "department",
        "policy",
        "trump",
        "biden",
    ),
    "Economy": (
        "economy",
        "economic",
        "inflation",
        "recession",
        "market",
        "stocks",
        "shares",
        "tariff",
        "jobs",
        "employment",
        "federal reserve",
        "interest rate",
        "interest rates",
        "gdp",
        "trade",
    ),
    "Tech": (
        "tech",
        "technology",
        "ai",
        "artificial intelligence",
        "software",
        "hardware",
        "chip",
        "chips",
        "apple",
        "google",
        "microsoft",
        "openai",
        "meta",
        "startup",
        "cyber",
    ),
    "Science": (
        "science",
        "scientists",
        "research",
        "study",
        "studies",
        "health",
        "medical",
        "medicine",
        "cancer",
        "climate",
        "nasa",
        "space",
        "laboratory",
        "university",
    ),
}


def _env_float(name: str, default: float) -> float:
    raw_value = os.getenv(name)
    if raw_value is None or raw_value == "":
        return default
    try:
        return float(raw_value)
    except ValueError:
        LOGGER.warning("Invalid %s=%r, using default %s", name, raw_value, default)
        return default


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None or raw_value == "":
        return default
    try:
        return int(raw_value)
    except ValueError:
        LOGGER.warning("Invalid %s=%r, using default %s", name, raw_value, default)
        return default


CLUSTER_SIMILARITY_THRESHOLD = _env_float(
    "CLUSTER_SIMILARITY_THRESHOLD", DEFAULT_CLUSTER_SIMILARITY_THRESHOLD
)
CLUSTER_TIME_WINDOW_HOURS = _env_int("CLUSTER_TIME_WINDOW_HOURS", DEFAULT_CLUSTER_TIME_WINDOW_HOURS)


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _to_datetime(value: Any) -> datetime | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    parsed = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.to_pydatetime()


def _safe_str(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def _infer_category(text: str, fallback: str = DEFAULT_STORY_CATEGORY) -> str:
    normalized_text = text.lower()
    scores: dict[str, int] = {category: 0 for category in CATEGORY_KEYWORDS}

    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            scores[category] += len(re.findall(rf"\b{re.escape(keyword)}\b", normalized_text))

    best_category = fallback
    best_score = 0
    for category in ("Politics", "Economy", "Tech", "Science"):
        score = scores.get(category, 0)
        if score > best_score:
            best_category = category
            best_score = score

    return best_category if best_score > 0 else fallback


def _article_text(row: pd.Series | dict[str, Any]) -> str:
    headline = _safe_str(row.get("headline"))
    snippet = _safe_str(row.get("snippet"))
    return f"{headline} {snippet}".strip()


def _story_age_hours(created_at: Any) -> float:
    created_dt = _to_datetime(created_at)
    if created_dt is None:
        return float("inf")
    delta = _now_utc() - created_dt.astimezone(timezone.utc)
    return max(delta.total_seconds() / 3600.0, 0.0)


def _recency_multiplier(age_hours: float) -> float:
    if age_hours < 6:
        return 1.0
    if age_hours < 24:
        return 0.7
    return 0.3


def _parse_story_id(value: Any) -> str:
    story_id = _safe_str(value)
    return story_id


def _valid_story_rows(stories_df: pd.DataFrame) -> pd.DataFrame:
    if stories_df.empty or "story_id" not in stories_df:
        return stories_df.iloc[0:0].copy()
    filtered = stories_df.copy()
    filtered["story_id"] = filtered["story_id"].map(_parse_story_id)
    filtered = filtered[filtered["story_id"] != ""]
    return filtered


def _valid_article_rows(articles_df: pd.DataFrame) -> pd.DataFrame:
    if articles_df.empty or "article_id" not in articles_df:
        return articles_df.iloc[0:0].copy()

    filtered = articles_df.copy()
    filtered["article_id"] = filtered["article_id"].map(_safe_str)
    filtered["story_id"] = filtered.get("story_id", pd.Series(dtype="object")).map(_safe_str)
    filtered["headline"] = filtered.get("headline", pd.Series(dtype="object")).map(_safe_str)
    filtered["snippet"] = filtered.get("snippet", pd.Series(dtype="object")).map(_safe_str)
    filtered["source_id"] = filtered.get("source_id", pd.Series(dtype="object")).map(_safe_str)
    filtered["published_at"] = filtered.get("published_at", pd.Series(dtype="object")).map(_safe_str)
    return filtered[filtered["article_id"] != ""]


def _story_text_map(articles_df: pd.DataFrame, assigned_only: bool = True) -> dict[str, str]:
    if articles_df.empty:
        return {}

    grouped = {}
    working = articles_df.copy()
    if assigned_only:
        working = working[working["story_id"].astype(str).str.strip() != ""]
        working = working[working["story_id"].astype(str).str.lower() != "nan"]

    for story_id, group in working.groupby("story_id", dropna=True):
        parts = []
        for _, row in group.iterrows():
            text = _article_text(row)
            if text:
                parts.append(text)
        grouped[_safe_str(story_id)] = " ".join(parts).strip()

    return grouped


def _story_payload(
    story_id: str,
    title: str,
    created_at: datetime,
    source_count: int,
    category: str = DEFAULT_STORY_CATEGORY,
) -> dict[str, Any]:
    age_hours = _story_age_hours(created_at)
    trending_score = round(source_count * _recency_multiplier(age_hours), 3)
    return {
        "story_id": story_id,
        "title": title,
        "category": category,
        "trending_score": trending_score,
        "source_count": int(source_count),
        "created_at": created_at.astimezone(timezone.utc).isoformat(),
    }


def _build_vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(stop_words="english", ngram_range=(1, 2))


def _find_best_story_match(
    article_text: str,
    article_published_at: datetime,
    story_state: dict[str, dict[str, Any]],
) -> tuple[str | None, float]:
    if not story_state:
        return None, 0.0

    eligible_story_ids = []
    eligible_texts = []
    for story_id, payload in story_state.items():
        created_at = payload.get("created_at")
        if not isinstance(created_at, datetime):
            continue
        age_hours = abs((article_published_at - created_at).total_seconds()) / 3600.0
        if age_hours > CLUSTER_TIME_WINDOW_HOURS:
            continue

        eligible_story_ids.append(story_id)
        eligible_texts.append(_safe_str(payload.get("text")))

    if not eligible_story_ids:
        return None, 0.0

    corpus = eligible_texts + [article_text]
    vectorizer = _build_vectorizer()
    matrix = vectorizer.fit_transform(corpus)
    similarity_scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    if similarity_scores.size == 0:
        return None, 0.0

    best_index = int(similarity_scores.argmax())
    best_score = float(similarity_scores[best_index])
    if best_score < CLUSTER_SIMILARITY_THRESHOLD:
        return None, best_score
    return eligible_story_ids[best_index], best_score


def _aggregate_story_rows(articles_df: pd.DataFrame) -> list[dict[str, Any]]:
    if articles_df.empty or "story_id" not in articles_df:
        return []

    aggregate_rows: list[dict[str, Any]] = []
    grouped_articles = articles_df[articles_df["story_id"].astype(str).str.strip() != ""]
    grouped_articles = grouped_articles[grouped_articles["story_id"].astype(str).str.lower() != "nan"]

    for story_id, group in grouped_articles.groupby("story_id", dropna=True):
        normalized_group = group.copy()
        normalized_group["published_dt"] = normalized_group["published_at"].map(_to_datetime)
        normalized_group = normalized_group.sort_values(by="published_dt", ascending=True, na_position="last")

        first_row = normalized_group.iloc[0]
        created_dt = _to_datetime(first_row.get("published_at")) or _now_utc()
        unique_sources = normalized_group["source_id"].map(_safe_str)
        source_count = unique_sources[unique_sources != ""].nunique()
        title = _safe_str(first_row.get("headline")) or "Untitled Story"
        text_parts = [
            _article_text(row)
            for _, row in normalized_group.iterrows()
            if _article_text(row)
        ]
        story_text = " ".join([title, *text_parts]).strip()
        category = _infer_category(story_text)

        aggregate_rows.append(
            {
                "story_id": _safe_str(story_id),
                "payload": _story_payload(
                    story_id=_safe_str(story_id),
                    title=title,
                    created_at=created_dt,
                    source_count=source_count,
                    category=category,
                ),
                "text": story_text,
            }
        )

    return aggregate_rows


def run_clustering() -> dict[str, int]:
    stories_df = _valid_story_rows(read_stories())
    articles_df = _valid_article_rows(read_articles())

    if articles_df.empty:
        LOGGER.info("No articles available for clustering")
        return {"assigned": 0, "created": 0, "stories_updated": 0}

    story_state: dict[str, dict[str, Any]] = {}
    for _, story_row in stories_df.iterrows():
        story_id = _safe_str(story_row.get("story_id"))
        if not story_id:
            continue
        story_state[story_id] = {
            "created_at": _to_datetime(story_row.get("created_at")) or _now_utc(),
            "text": "",
            "title": _safe_str(story_row.get("title")) or "Untitled Story",
            "category": _safe_str(story_row.get("category")) or DEFAULT_STORY_CATEGORY,
        }

    # Seed story text from already assigned articles so new items can match existing clusters.
    for story_id, text in _story_text_map(articles_df, assigned_only=True).items():
        if story_id not in story_state:
            story_state[story_id] = {
                "created_at": _now_utc(),
                "text": text,
                "title": "Untitled Story",
                "category": DEFAULT_STORY_CATEGORY,
            }
        else:
            story_state[story_id]["text"] = text

    unassigned_mask = articles_df["story_id"].isna() | (articles_df["story_id"].astype(str).str.strip() == "")
    unassigned_mask |= articles_df["story_id"].astype(str).str.lower() == "nan"
    unassigned_articles = articles_df[unassigned_mask].copy()

    if unassigned_articles.empty:
        aggregate_rows = _aggregate_story_rows(articles_df)
        for item in aggregate_rows:
            upsert_story(item["payload"])
        LOGGER.info("Clustering complete: no unassigned articles to process")
        return {"assigned": 0, "created": 0, "stories_updated": len(aggregate_rows)}

    unassigned_articles["published_dt"] = unassigned_articles["published_at"].map(_to_datetime)
    unassigned_articles = unassigned_articles.sort_values(by="published_dt", ascending=True, na_position="last")

    assigned_count = 0
    created_count = 0

    for _, article in unassigned_articles.iterrows():
        article_id = _safe_str(article.get("article_id"))
        article_text = _article_text(article)
        if not article_id or not article_text:
            continue

        published_at = _to_datetime(article.get("published_at")) or _now_utc()
        matched_story_id, _ = _find_best_story_match(article_text, published_at, story_state)

        if matched_story_id is None:
            matched_story_id = str(uuid4())
            created_count += 1
            inferred_category = _infer_category(article_text)
            story_state[matched_story_id] = {
                "created_at": published_at,
                "text": article_text,
                "title": _safe_str(article.get("headline")) or "Untitled Story",
                "category": inferred_category,
            }
        else:
            current_text = _safe_str(story_state[matched_story_id].get("text"))
            story_state[matched_story_id]["text"] = f"{current_text} {article_text}".strip()
            existing_created_at = story_state[matched_story_id].get("created_at")
            if isinstance(existing_created_at, datetime) and published_at < existing_created_at:
                story_state[matched_story_id]["created_at"] = published_at
            story_state[matched_story_id]["category"] = _infer_category(
                f"{_safe_str(story_state[matched_story_id].get('title'))} {story_state[matched_story_id].get('text', '')}"
            )

        if assign_story_id(article_id, matched_story_id):
            assigned_count += 1

    refreshed_articles_df = read_articles()
    aggregate_rows = _aggregate_story_rows(refreshed_articles_df)
    for item in aggregate_rows:
        upsert_story(item["payload"])

    LOGGER.info(
        "Clustering complete: assigned=%s created=%s stories_updated=%s",
        assigned_count,
        created_count,
        len(aggregate_rows),
    )
    return {
        "assigned": assigned_count,
        "created": created_count,
        "stories_updated": len(aggregate_rows),
    }
