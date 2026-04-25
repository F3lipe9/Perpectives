from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

from anthropic import Anthropic
from pydantic import ValidationError

from app.csv_store import read_articles, read_sources, read_summaries, write_summary
from app.models import Summary, SummarySchema

LOGGER = logging.getLogger(__name__)
MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
SYSTEM_PROMPT = (
    "You are a neutral political analyst for an objective news intelligence platform.\n"
    "Your role is strictly to synthesize factual information — never to editorialize or take positions.\n"
    "Clearly separate verified facts from interpretations.\n"
    "Never use loaded, inflammatory, or politically coded language.\n"
    "Return only valid JSON matching the exact schema requested."
)
SUMMARY_KEYS = (
    "what_happened",
    "why_it_matters",
    "stakeholders",
    "framing_left",
    "framing_center",
    "framing_right",
)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def _strip_code_fences(response_text: str) -> str:
    cleaned = response_text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[len("```json"):].strip()
    if cleaned.startswith("```"):
        cleaned = cleaned[len("```"):].strip()
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()
    return cleaned


def safe_parse_summary(response_text: str) -> SummarySchema:
    cleaned = _strip_code_fences(response_text)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start == -1 or end <= start:
            raise ValueError("Could not parse Claude response") from None
        data = json.loads(cleaned[start:end])

    missing_keys = [key for key in SUMMARY_KEYS if key not in data]
    if missing_keys:
        raise ValueError(f"Claude response missing keys: {', '.join(missing_keys)}")

    return SummarySchema(**data)


def _anthropic_client() -> Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY is not configured")
    return Anthropic(api_key=api_key)


def _combine_article_source_data() -> list[dict[str, Any]]:
    articles_df = read_articles()
    sources_df = read_sources()

    if articles_df.empty:
        return []

    merged_df = articles_df.copy()
    if not sources_df.empty and "source_id" in merged_df and "source_id" in sources_df:
        merged_df = merged_df.merge(
            sources_df[["source_id", "name", "bias_label"]],
            on="source_id",
            how="left",
        )
    else:
        merged_df["name"] = ""
        merged_df["bias_label"] = ""

    return merged_df.to_dict(orient="records")


def build_user_prompt(articles: list[dict[str, Any]]) -> str:
    if not articles:
        raise ValueError("build_user_prompt requires at least one article")

    prompt_lines = [
        f"Here are {len(articles)} articles covering the same news event from outlets across the political spectrum:",
        "",
    ]

    for article in articles:
        source_name = _normalize_text(article.get("name") or article.get("source_name") or article.get("source_id"))
        bias_label = _normalize_text(article.get("bias_label")) or "UNKNOWN"
        headline = _normalize_text(article.get("headline"))
        snippet = _normalize_text(article.get("snippet"))

        prompt_lines.extend(
            [
                f"SOURCE: {source_name} (BIAS: {bias_label})",
                f"HEADLINE: {headline}",
                f"SNIPPET: {snippet}",
                "",
            ]
        )

    prompt_lines.extend(
        [
            "Return a JSON object with exactly these keys:",
            '- "what_happened": string, 2-3 sentence factual summary of the event',
            '- "why_it_matters": string, 1-2 sentence explanation of significance',
            '- "stakeholders": array of objects with keys "name", "role", "position"',
            '- "framing_left": string, how left-leaning outlets frame this story (2-3 bullet points as newline-separated text)',
            '- "framing_center": string, how centrist outlets frame this story (1-2 bullet points)',
            '- "framing_right": string, how right-leaning outlets frame this story (2-3 bullet points)',
            "",
            'CRITICAL: The framing fields are DESCRIPTIVE ("Left sources emphasize X"), never EVALUATIVE ("Left sources are wrong"). Do not indicate which framing is more accurate.',
        ]
    )

    return "\n".join(prompt_lines).strip()


def _summary_row_from_payload(story_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "story_id": story_id,
        "what_happened": payload["what_happened"],
        "why_it_matters": payload["why_it_matters"],
        "stakeholders": json.dumps(payload["stakeholders"], ensure_ascii=False),
        "framing_left": payload["framing_left"],
        "framing_center": payload["framing_center"],
        "framing_right": payload["framing_right"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def _cache_hit(story_id: str) -> Summary | None:
    summaries_df = read_summaries()
    if summaries_df.empty or "story_id" not in summaries_df:
        return None

    match = summaries_df[summaries_df["story_id"].astype(str) == story_id]
    if match.empty:
        return None

    row = match.iloc[0].to_dict()
    stakeholders_raw = _normalize_text(row.get("stakeholders"))
    try:
        stakeholders_value = json.loads(stakeholders_raw) if stakeholders_raw else []
    except json.JSONDecodeError:
        stakeholders_value = []

    try:
        return Summary(
            story_id=_normalize_text(row.get("story_id")),
            what_happened=_normalize_text(row.get("what_happened")),
            why_it_matters=_normalize_text(row.get("why_it_matters")),
            stakeholders=stakeholders_value,
            framing_left=_normalize_text(row.get("framing_left")),
            framing_center=_normalize_text(row.get("framing_center")),
            framing_right=_normalize_text(row.get("framing_right")),
            generated_at=row.get("generated_at") or datetime.now(timezone.utc),
        )
    except ValidationError:
        return None


def summarize_story(story_id: str, force: bool = False) -> Summary:
    normalized_story_id = _normalize_text(story_id)
    if not normalized_story_id:
        raise ValueError("summarize_story requires a non-empty story_id")

    cached_summary = None if force else _cache_hit(normalized_story_id)
    if cached_summary is not None:
        return cached_summary

    article_rows = [
        row
        for row in _combine_article_source_data()
        if _normalize_text(row.get("story_id")) == normalized_story_id
    ]
    if not article_rows:
        raise ValueError(f"No articles found for story_id={normalized_story_id}")

    client = _anthropic_client()
    prompt = build_user_prompt(article_rows)

    try:
        response = client.messages.create(
            model=MODEL_NAME,
            max_tokens=1200,
            temperature=0,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as exc:  # pragma: no cover - external API failure path
        LOGGER.exception("Anthropic request failed for story %s", normalized_story_id)
        raise RuntimeError("Claude request failed") from exc

    response_text = "".join(
        block.text
        for block in getattr(response, "content", [])
        if getattr(block, "type", None) == "text" and getattr(block, "text", None)
    ).strip()
    if not response_text:
        raise ValueError("Claude returned an empty response")

    summary_schema = safe_parse_summary(response_text)
    try:
        validated_summary = Summary(
            story_id=normalized_story_id,
            what_happened=summary_schema.what_happened,
            why_it_matters=summary_schema.why_it_matters,
            stakeholders=summary_schema.stakeholders,
            framing_left=summary_schema.framing_left,
            framing_center=summary_schema.framing_center,
            framing_right=summary_schema.framing_right,
            generated_at=datetime.now(timezone.utc),
        )
    except ValidationError as exc:
        raise ValueError("Claude summary failed validation") from exc

    summary_row = _summary_row_from_payload(normalized_story_id, validated_summary.model_dump())
    write_summary(summary_row)
    return validated_summary
