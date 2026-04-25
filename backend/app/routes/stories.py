from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from app.csv_store import read_stories
from app.models import Story

router = APIRouter(prefix="/stories", tags=["stories"])


def _to_story_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []

    working = df.copy()
    working["trending_score"] = pd.to_numeric(working.get("trending_score"), errors="coerce").fillna(0)
    working["source_count"] = pd.to_numeric(working.get("source_count"), errors="coerce").fillna(0).astype(int)
    working = working.sort_values(by="trending_score", ascending=False, na_position="last")
    return working.to_dict(orient="records")


@router.get("", response_model=list[Story])
def list_stories(
    category: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Story]:
    stories_df = read_stories()
    if stories_df.empty:
        return []

    if category:
        if "category" in stories_df.columns:
            stories_df = stories_df[stories_df["category"].astype(str) == category]
        else:
            stories_df = stories_df.iloc[0:0]

    stories = _to_story_records(stories_df)[:limit]
    return [Story(**row) for row in stories]


@router.get("/{story_id}", response_model=Story)
def get_story(story_id: str) -> Story:
    stories_df = read_stories()
    if stories_df.empty or "story_id" not in stories_df:
        raise HTTPException(status_code=404, detail="Story not found")

    match = stories_df[stories_df["story_id"].astype(str) == story_id]
    if match.empty:
        raise HTTPException(status_code=404, detail="Story not found")

    row = match.iloc[0].to_dict()
    row["trending_score"] = float(pd.to_numeric(pd.Series([row.get("trending_score")]), errors="coerce").fillna(0).iloc[0])
    row["source_count"] = int(pd.to_numeric(pd.Series([row.get("source_count")]), errors="coerce").fillna(0).iloc[0])
    return Story(**row)
