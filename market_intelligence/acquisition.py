import logging
from calendar import timegm
from datetime import UTC, date, datetime
from urllib.parse import urlparse

import feedparser
import requests
import trafilatura
from bs4 import BeautifulSoup

from .reporting import is_in_reporting_window
from .schemas import (
    AcquiredArticle,
    ArticleCandidate,
    ArticleText,
    TextKind,
)
from .sources import APPROVED_HOSTS, FEEDS, FEED_PROVIDERS


logger = logging.getLogger(__name__)


class AcquisitionError(Exception):
    pass


def is_approved_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False

    return (
        parsed.scheme == "https"
        and parsed.netloc.lower() in APPROVED_HOSTS
    )


def fetch(url: str) -> requests.Response:
    if not is_approved_url(url):
        raise AcquisitionError(f"Unapproved URL: {url}")

    try:
        response = requests.get(
            url,
            timeout=20,
            allow_redirects=False,
        )

        response.raise_for_status()

    except requests.RequestException as exc:
        raise AcquisitionError(
            f"Retrieval failed: {url}"
        ) from exc

    if response.status_code != 200:
        raise AcquisitionError(
            f"Unexpected HTTP status {response.status_code}: {url}"
        )

    return response


def normalise_entry(
    entry: feedparser.FeedParserDict,
    asset_class: str,
    provider: str,
    feed_name: str,
    feed_retrieved_at: datetime,
) -> ArticleCandidate | None:

    title = entry.get("title")
    url = entry.get("link")
    published = entry.get("published_parsed")

    # TODO: decide if title is really necessary
    if not title or not url or published is None:
        logger.warning(f"Entry from feed '{feed_name}' is missing required metadata")
        return None

    if not is_approved_url(url):
        logger.warning(f"Skipping unapproved article: {url}")
        return None

    # Normalise the hostname and remove URL fragments.
    parsed = urlparse(url)
    url = parsed._replace(
        netloc=parsed.netloc.lower(),
        fragment="",
    ).geturl()

    return ArticleCandidate(
        url=url,
        provider=provider,
        title=title.strip(),
        published_at=datetime.fromtimestamp(
            timegm(published), tz=UTC
        ),
        published_raw=entry.get("published"),
        feed_retrieved_at=feed_retrieved_at,
        candidate_asset_class=asset_class,
        feed_name=feed_name,
        rss_summary=entry.get("summary") or "",
    )


def discover_candidates(
    reporting_date: date,
) -> list[ArticleCandidate]:

    candidates = []
    seen = set()

    for asset_class, feeds in FEEDS.items():
        for name, url in feeds.items():
            response = fetch(url)
            retrieved_at = datetime.now(UTC)
            provider = FEED_PROVIDERS[urlparse(url).netloc]

            feed = feedparser.parse(response.content)

            if feed.bozo:
                raise AcquisitionError(
                    f"Feed parsing failed: {name}"
                ) from feed.bozo_exception

            if not feed.version:
                raise AcquisitionError(
                    f"Unrecognised feed format: {name}"
                )

            logger.info(f"{name}: {len(feed.entries)} entries")

            for entry in feed.entries:
                candidate = normalise_entry(
                    entry,
                    asset_class,
                    provider,
                    name,
                    retrieved_at,
                )

                if candidate is None:
                    continue

                if not is_in_reporting_window(candidate, reporting_date):
                    continue

                key = (candidate.url, candidate.candidate_asset_class)

                if key not in seen:
                    seen.add(key)
                    candidates.append(candidate)

    return candidates


def extract_article_text(
    url: str,
    rss_summary: str = "",
) -> ArticleText:

    response = fetch(url)

    text = trafilatura.extract(
        response.content,
        include_comments=False,
        include_tables=True,
    )

    if text and text.strip():
        return ArticleText(text.strip(), TextKind.FULL_TEXT)

    parsed = urlparse(url)

    # Press Corner fallback.
    if (
        parsed.hostname == "ec.europa.eu"
        and parsed.path.startswith("/commission/presscorner/")
    ):
        excerpt = BeautifulSoup(
            rss_summary, "html.parser"
        ).get_text(separator=" ", strip=True)

        if excerpt:
            return ArticleText(excerpt, TextKind.RSS_EXCERPT)

    raise AcquisitionError(f"No article text extracted: {url}")


def acquire_articles(
    reporting_date: date,
    max_articles_per_asset: int = 10,
) -> list[AcquiredArticle]:

    if max_articles_per_asset < 1:
        raise ValueError("Article limit must be positive")

    candidates = sorted(
        discover_candidates(reporting_date),
        key=lambda candidate: (
            candidate.published_at,
            candidate.url,
        ),
        reverse=True,
    )

    articles = []
    counts = {}
    cache = {}

    for candidate in candidates:
        asset = candidate.candidate_asset_class

        if counts.get(asset, 0) >= max_articles_per_asset:
            continue

        # Avoid downloading an article twice if it appears
        # under multiple candidate asset classes.
        if candidate.url not in cache:
            content = extract_article_text(
                candidate.url,
                candidate.rss_summary,
            )

            retrieved_at = (
                candidate.feed_retrieved_at
                if content.kind == TextKind.RSS_EXCERPT
                else datetime.now(UTC)
            )

            cache[candidate.url] = (content, retrieved_at)

        content, retrieved_at = cache[candidate.url]

        articles.append(
            AcquiredArticle(
                candidate=candidate,
                content=content,
                retrieved_at=retrieved_at,
            )
        )

        counts[asset] = counts.get(asset, 0) + 1

    return articles


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    articles = acquire_articles(date(2026, 12, 18))

    for article in articles:
        print(f"\n{article.candidate.title}")
        print(f"Asset class: {article.candidate.candidate_asset_class}")
        print(f"Text kind: {article.content.kind}")
        print(f"Characters: {len(article.content.text)}")

    print(f"\nTotal articles: {len(articles)}")