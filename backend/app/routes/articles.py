from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
from fastapi import APIRouter

from app.csv_store import read_articles, read_sources
from app.models import Article

router = APIRouter(prefix="/stories/{story_id}/articles", tags=["articles"])


def _normalize_published_at(value: object) -> datetime:
    parsed_value = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(parsed_value):
        raise ValueError(f"Invalid published_at value: {value!r}")
    return parsed_value.to_pydatetime()


@router.get("")
def list_story_articles(story_id: str) -> list[dict[str, Any]]:
    articles_df = read_articles()
    if articles_df.empty or "story_id" not in articles_df:
        return []

    matches = articles_df[articles_df["story_id"].astype(str) == story_id].copy()
    if matches.empty:
        return []

    sources_df = read_sources()
    if not sources_df.empty and "source_id" in matches and "source_id" in sources_df:
        matches = matches.merge(
            sources_df[["source_id", "name", "bias_label"]],
            on="source_id",
            how="left",
        )
    else:
        matches["name"] = ""
        matches["bias_label"] = ""

    matches["story_id"] = matches["story_id"].astype(str)
    matches["article_id"] = matches["article_id"].astype(str)

    response_rows: list[dict[str, Any]] = []
    for _, row in matches.iterrows():
        row_data = row.to_dict()
        row_data["published_at"] = _normalize_published_at(row_data.get("published_at"))
        article_dict = Article(**row_data).model_dump()
        article_dict["bias_label"] = row.get("bias_label") or ""
        article_dict["source_name"] = row.get("name") or ""
        response_rows.append(article_dict)

    return response_rows
