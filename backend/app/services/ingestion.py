from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

import feedparser
import httpx
import pandas as pd

from app.csv_store import append_articles, read_articles, read_sources

LOGGER = logging.getLogger(__name__)
SNIPPET_MAX_LENGTH = 300
HTTP_TIMEOUT_SECONDS = 20.0
NEWSAPI_ENDPOINT = "https://newsapi.org/v2/top-headlines"
NEWSAPI_EVERYTHING_ENDPOINT = "https://newsapi.org/v2/everything"
NEWSAPI_SOURCE_MAP = {
    "reuters-world": "reuters",
    "afp-world": "associated-press",
    "nytimes-world": "the-new-york-times",
    "fox-politics": "fox-news",
}
NEWSAPI_BROAD_QUERIES = [
    "politics OR congress OR white house OR senate OR election",
    "economy OR markets OR inflation OR jobs OR federal reserve",
    "technology OR AI OR startup OR software OR semiconductor",
    "science OR NASA OR climate OR research OR medicine",
    "world OR war OR diplomacy OR conflict OR summit",
]
NEWSAPI_CURATED_SOURCE_LOOKUP = {value: key for key, value in NEWSAPI_SOURCE_MAP.items()}
NEWSAPI_CURATED_NAME_LOOKUP = {
    "reuters world": "reuters-world",
    "ap news": "afp-world",
    "associated press": "afp-world",
    "the new york times": "nytimes-world",
    "fox news politics": "fox-politics",
}


def _coerce_row(source_row: Mapping[str, Any] | pd.Series) -> dict[str, Any]:
    if isinstance(source_row, pd.Series):
        return source_row.to_dict()
    return dict(source_row)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def _truncate_snippet(value: Any) -> str:
    snippet = _normalize_text(value)
    return snippet[:SNIPPET_MAX_LENGTH]


def _extract_published_at(entry: Any) -> str:
    for key in ("published", "updated", "created"):
        value = getattr(entry, key, None)
        if value:
            return _normalize_text(value)

    parsed_time = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if parsed_time:
        return datetime(*parsed_time[:6], tzinfo=timezone.utc).isoformat()

    return datetime.now(timezone.utc).isoformat()


def _entry_url(entry: Any) -> str:
    for key in ("link", "href", "id"):
        value = getattr(entry, key, None)
        if value:
            return _normalize_text(value)
    return ""


def _entry_snippet(entry: Any) -> str:
    for key in ("summary", "description", "subtitle"):
        value = getattr(entry, key, None)
        if value:
            return _truncate_snippet(value)

    content = getattr(entry, "content", None)
    if content:
        first_content = content[0] if isinstance(content, list) and content else content
        text = getattr(first_content, "value", None)
        if text:
            return _truncate_snippet(text)

    return ""


def _newsapi_key() -> str:
    env_value = _normalize_text(os.getenv("NEWS_API_KEY"))
    if env_value:
        return env_value

    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.exists():
        return ""

    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped_line = line.strip()
            if not stripped_line or stripped_line.startswith("#") or "=" not in stripped_line:
                continue

            key, value = stripped_line.split("=", 1)
            if key.strip() == "NEWS_API_KEY":
                return _normalize_text(value)
    except OSError:
        return ""

    return ""


def _newsapi_source_id(source_row: Mapping[str, Any] | pd.Series) -> str:
    source = _coerce_row(source_row)
    source_id = _normalize_text(source.get("source_id"))
    if source_id in NEWSAPI_SOURCE_MAP:
        return NEWSAPI_SOURCE_MAP[source_id]

    name = _normalize_text(source.get("name"))
    if name:
        return name.lower().replace(" ", "-")

    return ""


def _slugify(value: str) -> str:
    slug = "".join(character.lower() if character.isalnum() else "-" for character in value)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def _newsapi_article_source_id(article: Mapping[str, Any]) -> str:
    article_source = article.get("source") or {}
    if not isinstance(article_source, Mapping):
        article_source = {}

    source_id = _normalize_text(article_source.get("id"))
    source_name = _normalize_text(article_source.get("name"))

    if source_id in NEWSAPI_CURATED_SOURCE_LOOKUP:
        return NEWSAPI_CURATED_SOURCE_LOOKUP[source_id]

    normalized_name = source_name.lower()
    if normalized_name in NEWSAPI_CURATED_NAME_LOOKUP:
        return NEWSAPI_CURATED_NAME_LOOKUP[normalized_name]

    if source_id:
        return f"newsapi-{_slugify(source_id)}"

    if source_name:
        return f"newsapi-{_slugify(source_name)}"

    return "newsapi-unknown"


def _fetch_newsapi_articles(source_row: Mapping[str, Any] | pd.Series) -> list[dict[str, Any]]:
    source = _coerce_row(source_row)
    source_id = _normalize_text(source.get("source_id"))
    api_source_id = _newsapi_source_id(source)
    api_key = _newsapi_key()

    if not api_key:
        LOGGER.info("NEWS_API_KEY is not configured; falling back to RSS for %s", source_id)
        return []

    if not api_source_id:
        LOGGER.warning("Skipping NewsAPI fetch for %s because no source mapping exists", source_id)
        return []

    params = {
        "sources": api_source_id,
        "pageSize": 100,
        "page": 1,
        "apiKey": api_key,
    }

    try:
        response = httpx.get(NEWSAPI_ENDPOINT, params=params, timeout=HTTP_TIMEOUT_SECONDS)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        LOGGER.warning("Failed to fetch NewsAPI articles for %s (%s): %s", source_id, api_source_id, exc)
        return []

    payload = response.json()
    if payload.get("status") != "ok":
        LOGGER.warning(
            "NewsAPI returned an error for %s (%s): %s",
            source_id,
            api_source_id,
            payload.get("message") or payload.get("code") or "unknown error",
        )
        return []

    existing_urls = _load_existing_urls()
    new_rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    articles = payload.get("articles") or []

    for article in articles:
        url = _normalize_text(article.get("url"))
        if not url or url in existing_urls or url in seen_urls:
            continue

        seen_urls.add(url)
        title = _normalize_text(article.get("title"))
        description = _truncate_snippet(article.get("description") or article.get("content"))
        published_at = _normalize_text(article.get("publishedAt"))
        if not published_at:
            published_at = datetime.now(timezone.utc).isoformat()

        new_rows.append(
            {
                "article_id": str(uuid4()),
                "story_id": None,
                "source_id": source_id,
                "headline": title,
                "url": url,
                "snippet": description,
                "published_at": published_at,
            }
        )

    LOGGER.info("Fetched %s new NewsAPI articles from %s", len(new_rows), source_id)
    return new_rows


def _fetch_newsapi_everything(query: str) -> list[dict[str, Any]]:
    api_key = _newsapi_key()
    if not api_key:
        return []

    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 100,
        "page": 1,
        "from": (datetime.now(timezone.utc) - timedelta(hours=72)).date().isoformat(),
        "apiKey": api_key,
    }

    try:
        response = httpx.get(NEWSAPI_EVERYTHING_ENDPOINT, params=params, timeout=HTTP_TIMEOUT_SECONDS)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        LOGGER.warning("Failed to fetch NewsAPI everything results for %r: %s", query, exc)
        return []

    payload = response.json()
    if payload.get("status") != "ok":
        LOGGER.warning(
            "NewsAPI everything returned an error for %r: %s",
            query,
            payload.get("message") or payload.get("code") or "unknown error",
        )
        return []

    existing_urls = _load_existing_urls()
    new_rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for article in payload.get("articles") or []:
        url = _normalize_text(article.get("url"))
        if not url or url in existing_urls or url in seen_urls:
            continue

        seen_urls.add(url)
        title = _normalize_text(article.get("title"))
        description = _truncate_snippet(article.get("description") or article.get("content"))
        published_at = _normalize_text(article.get("publishedAt"))
        if not published_at:
            published_at = datetime.now(timezone.utc).isoformat()

        new_rows.append(
            {
                "article_id": str(uuid4()),
                "story_id": None,
                "source_id": _newsapi_article_source_id(article),
                "headline": title,
                "url": url,
                "snippet": description,
                "published_at": published_at,
            }
        )

    LOGGER.info("Fetched %s broad NewsAPI articles for query %r", len(new_rows), query)
    return new_rows


def _load_existing_urls() -> set[str]:
    articles_df = read_articles()
    if articles_df.empty or "url" not in articles_df:
        return set()

    urls = articles_df["url"].dropna().astype(str).map(str.strip)
    return {url for url in urls if url}


def fetch_source(source_row: Mapping[str, Any] | pd.Series) -> list[dict[str, Any]]:
    newsapi_rows = _fetch_newsapi_articles(source_row)
    if newsapi_rows:
        return newsapi_rows

    source = _coerce_row(source_row)
    rss_url = _normalize_text(source.get("rss_url"))
    if not rss_url:
        LOGGER.warning("Skipping source without rss_url: %s", source.get("source_id"))
        return []

    source_id = _normalize_text(source.get("source_id"))
    if not source_id:
        LOGGER.warning("Skipping source without source_id for rss_url %s", rss_url)
        return []

    try:
        response = httpx.get(rss_url, timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        LOGGER.warning("Failed to fetch RSS feed for %s (%s): %s", source_id, rss_url, exc)
        return []

    parsed_feed = feedparser.parse(response.content)
    entries = getattr(parsed_feed, "entries", []) or []
    existing_urls = _load_existing_urls()
    new_rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for entry in entries:
        url = _entry_url(entry)
        if not url or url in existing_urls or url in seen_urls:
            continue

        seen_urls.add(url)
        new_rows.append(
            {
                "article_id": str(uuid4()),
                "story_id": None,
                "source_id": source_id,
                "headline": _normalize_text(getattr(entry, "title", "")),
                "url": url,
                "snippet": _entry_snippet(entry),
                "published_at": _extract_published_at(entry),
            }
        )

    LOGGER.info("Fetched %s new articles from %s", len(new_rows), source_id)
    return new_rows


def run_ingest_cycle() -> int:
    sources_df = read_sources()
    if sources_df.empty:
        LOGGER.info("No sources available for ingestion")
        return 0

    all_new_rows: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    existing_urls = _load_existing_urls()

    for _, source_row in sources_df.iterrows():
        fetched_rows = fetch_source(source_row)
        for row in fetched_rows:
            url = _normalize_text(row.get("url"))
            if not url or url in existing_urls or url in seen_urls:
                continue
            seen_urls.add(url)
            all_new_rows.append(row)

    if _newsapi_key():
        for query in NEWSAPI_BROAD_QUERIES:
            for row in _fetch_newsapi_everything(query):
                url = _normalize_text(row.get("url"))
                if not url or url in existing_urls or url in seen_urls:
                    continue
                seen_urls.add(url)
                all_new_rows.append(row)

    if not all_new_rows:
        LOGGER.info("Ingest cycle completed with no new articles")
        return 0

    inserted_count = append_articles(all_new_rows)
    LOGGER.info("Ingest cycle appended %s new articles", inserted_count)
    return inserted_count
