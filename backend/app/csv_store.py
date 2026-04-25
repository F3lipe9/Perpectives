from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)
CSV_LOCK = threading.Lock()

STORIES_COLUMNS = [
    "story_id",
    "title",
    "category",
    "trending_score",
    "source_count",
    "created_at",
]

ARTICLES_COLUMNS = [
    "article_id",
    "story_id",
    "source_id",
    "headline",
    "url",
    "snippet",
    "published_at",
]

SOURCES_COLUMNS = ["source_id", "name", "bias_label", "rss_url", "logo_url"]

SUMMARIES_COLUMNS = [
    "story_id",
    "what_happened",
    "why_it_matters",
    "stakeholders",
    "framing_left",
    "framing_center",
    "framing_right",
    "generated_at",
]


def _data_dir() -> Path:
    env_path = os.getenv("DATA_DIR")
    if env_path:
        data_dir = Path(env_path)
        if not data_dir.is_absolute():
            data_dir = Path(__file__).resolve().parents[1] / data_dir
        return data_dir
    return Path(__file__).resolve().parents[1] / "data"


def _csv_path(file_name: str) -> Path:
    return _data_dir() / file_name


def _empty_df(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(columns=columns)


def _ensure_csv(file_name: str, columns: list[str]) -> Path:
    data_dir = _data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / file_name
    if not path.exists():
        _empty_df(columns).to_csv(path, index=False)
        LOGGER.info("Created missing CSV file at %s", path)
    return path


def _read_csv(file_name: str, columns: list[str], create_if_missing: bool = True) -> pd.DataFrame:
    path = _ensure_csv(file_name, columns) if create_if_missing else _csv_path(file_name)
    if not path.exists():
        return _empty_df(columns)

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return _empty_df(columns)

    # Keep output shape stable even when CSVs are manually edited.
    return df.reindex(columns=columns)


def _write_csv(df: pd.DataFrame, file_name: str, columns: list[str]) -> None:
    path = _ensure_csv(file_name, columns)
    df.reindex(columns=columns).to_csv(path, index=False)


def read_stories() -> pd.DataFrame:
    with CSV_LOCK:
        return _read_csv("stories.csv", STORIES_COLUMNS)


def read_articles() -> pd.DataFrame:
    with CSV_LOCK:
        return _read_csv("articles.csv", ARTICLES_COLUMNS)


def read_sources() -> pd.DataFrame:
    with CSV_LOCK:
        return _read_csv("sources.csv", SOURCES_COLUMNS, create_if_missing=False)


def read_summaries() -> pd.DataFrame:
    with CSV_LOCK:
        return _read_csv("summaries.csv", SUMMARIES_COLUMNS)


def append_articles(rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0

    with CSV_LOCK:
        existing_df = _read_csv("articles.csv", ARTICLES_COLUMNS)
        incoming_df = pd.DataFrame(rows)
        merged_df = pd.concat([existing_df, incoming_df], ignore_index=True)
        _write_csv(merged_df, "articles.csv", ARTICLES_COLUMNS)
        return len(incoming_df)


def upsert_story(row: dict[str, Any]) -> None:
    story_id = row.get("story_id")
    if not story_id:
        raise ValueError("upsert_story requires a non-empty 'story_id'")

    with CSV_LOCK:
        stories_df = _read_csv("stories.csv", STORIES_COLUMNS)
        incoming_df = pd.DataFrame([row])
        if "story_id" in stories_df and (stories_df["story_id"] == story_id).any():
            stories_df.loc[stories_df["story_id"] == story_id, STORIES_COLUMNS] = incoming_df.reindex(
                columns=STORIES_COLUMNS
            ).iloc[0].values
        else:
            stories_df = pd.concat([stories_df, incoming_df], ignore_index=True)

        _write_csv(stories_df, "stories.csv", STORIES_COLUMNS)


def write_summary(row: dict[str, Any]) -> None:
    story_id = row.get("story_id")
    if not story_id:
        raise ValueError("write_summary requires a non-empty 'story_id'")

    with CSV_LOCK:
        summaries_df = _read_csv("summaries.csv", SUMMARIES_COLUMNS)
        incoming_df = pd.DataFrame([row])
        if "story_id" in summaries_df and (summaries_df["story_id"] == story_id).any():
            summaries_df.loc[summaries_df["story_id"] == story_id, SUMMARIES_COLUMNS] = incoming_df.reindex(
                columns=SUMMARIES_COLUMNS
            ).iloc[0].values
        else:
            summaries_df = pd.concat([summaries_df, incoming_df], ignore_index=True)

        _write_csv(summaries_df, "summaries.csv", SUMMARIES_COLUMNS)


def assign_story_id(article_id: str, story_id: str) -> bool:
    with CSV_LOCK:
        articles_df = _read_csv("articles.csv", ARTICLES_COLUMNS)
        mask = articles_df["article_id"] == article_id
        if not mask.any():
            return False

        articles_df["story_id"] = articles_df["story_id"].astype("object")
        articles_df.loc[mask, "story_id"] = str(story_id)
        _write_csv(articles_df, "articles.csv", ARTICLES_COLUMNS)
        return True