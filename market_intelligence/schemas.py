from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from typing import Literal

from pydantic import BaseModel


class TextKind(StrEnum):
    FULL_TEXT = "full_text"
    RSS_EXCERPT = "rss_excerpt"


@dataclass(frozen=True)
class ArticleText:
    text: str
    kind: TextKind


@dataclass(frozen=True)
class ArticleCandidate:
    url: str
    provider: str
    title: str
    published_at: datetime
    published_raw: str | None
    feed_retrieved_at: datetime
    candidate_asset_class: str
    # TODO: clarify what feed_name is (example)
    feed_name: str
    # TODO: clarify what rss_summary is (example)
    rss_summary: str

@dataclass(frozen=True)
class AcquiredArticle:
    candidate: ArticleCandidate
    content: ArticleText
    retrieved_at: datetime

class AssetSummary(BaseModel):
    summary: str | None
    source_ids: list[int]


class AttentionAssessment(BaseModel):
    asset_class: str
    priority: Literal["high", "low"]
    # TODO: decide how necessary this attribute is
    justification: str


class CrossAssetSummary(BaseModel):
    summary: str | None
    assessments: list[AttentionAssessment]

# TODO: in the dataclass below, some types may be a bit ambiguous--what is the str in asset_summaries' and
# what is the int in sources'?
@dataclass(frozen=True)
class BriefingResult:
    asset_summaries: dict[str, AssetSummary]
    cross_asset: CrossAssetSummary
    sources: dict[int, AcquiredArticle]