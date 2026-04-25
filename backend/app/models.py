from __future__ import annotations

from datetime import datetime
import json
from typing import Literal

from pydantic import BaseModel, Field, field_validator

CategoryLabel = Literal["Politics", "Economy", "World", "Tech", "Science"]
BiasLabel = Literal["LEFT", "CENTER", "RIGHT"]


class Story(BaseModel):
    story_id: str
    title: str
    category: CategoryLabel
    trending_score: float = Field(ge=0)
    source_count: int = Field(ge=0)
    created_at: datetime


class Article(BaseModel):
    article_id: str
    story_id: str | None = None
    source_id: str
    headline: str
    url: str
    snippet: str = Field(max_length=300)
    published_at: datetime


class Source(BaseModel):
    source_id: str
    name: str
    bias_label: BiasLabel
    rss_url: str
    logo_url: str


class Stakeholder(BaseModel):
    name: str
    role: str
    position: str


class SummarySchema(BaseModel):
    what_happened: str
    why_it_matters: str
    stakeholders: list[Stakeholder]
    framing_left: str
    framing_center: str
    framing_right: str

    @field_validator("stakeholders", mode="before")
    @classmethod
    def _parse_stakeholders(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return []
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return []
        return value


class Summary(SummarySchema):
    story_id: str
    generated_at: datetime
