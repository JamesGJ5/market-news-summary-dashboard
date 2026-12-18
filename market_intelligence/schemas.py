from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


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