from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.csv_store import read_summaries
from app.models import Summary
from app.services.claude import summarize_story

router = APIRouter(prefix="/stories/{story_id}/summary", tags=["summaries"])


@router.get("", response_model=Summary)
def get_summary(story_id: str) -> Summary:
    summaries_df = read_summaries()
    if summaries_df.empty or "story_id" not in summaries_df:
        raise HTTPException(status_code=404, detail="Summary not found")

    match = summaries_df[summaries_df["story_id"].astype(str) == story_id]
    if match.empty:
        raise HTTPException(status_code=404, detail="Summary not found")

    row = match.iloc[0].to_dict()
    row["story_id"] = str(row.get("story_id", story_id))
    return Summary(**row)


@router.post("", response_model=Summary)
def generate_summary(story_id: str, force: bool = Query(default=False)) -> Summary:
    try:
        return summarize_story(story_id=story_id, force=force)
    except ValueError as exc:
        message = str(exc)
        if "ANTHROPIC_API_KEY is not configured" in message:
            raise HTTPException(status_code=503, detail=message) from exc
        if "No articles found" in message:
            raise HTTPException(status_code=404, detail=message) from exc
        raise HTTPException(status_code=400, detail=message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
