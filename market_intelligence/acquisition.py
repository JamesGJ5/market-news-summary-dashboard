from urllib.parse import urlparse

import feedparser
import requests
import trafilatura
from bs4 import BeautifulSoup
from calendar import timegm
from datetime import UTC, datetime, date
from .reporting import is_in_reporting_window

from .sources import FEEDS, APPROVED_HOSTS, FEED_PROVIDERS

from .schemas import ArticleText, ArticleCandidate, TextKind


def inspect_feeds(reporting_date: date):
    for asset_class, feeds in FEEDS.items():
        for name, url in feeds.items():
            print(f"\n{asset_class.upper()} | {name}")

            try:
                response = requests.get(
                    url,
                    timeout=20,
                    allow_redirects=False,
                )

                if response.is_redirect:
                    print("Redirect requires review")
                    continue

                response.raise_for_status()

            except requests.RequestException as exc:
                print(f"Retrieval failed: {exc}")
                continue

            feed = feedparser.parse(response.content)

            if feed.bozo:
                print(f"Parsing warning: {feed.bozo_exception}")

            print(f"Entries: {len(feed.entries)}")

            feed_retrieved_at = datetime.now(UTC)
            provider = FEED_PROVIDERS[urlparse(url).netloc]

            # TODO: consider adding a type hint for entry
            for entry in feed.entries:
                candidate = normalise_entry(
                    entry,
                    asset_class,
                    provider,
                    name,
                    feed_retrieved_at,
                )

                if candidate is None:
                    continue

                if is_in_reporting_window(candidate, reporting_date):
                    print(candidate.published_at, candidate.title)

def extract_article_text(
    url: str,
    rss_summary: str = "",
) -> ArticleText | None:

    parsed_url = urlparse(url)

    if (
        parsed_url.scheme != "https"
        or parsed_url.netloc.lower() not in APPROVED_HOSTS
    ):
        print(f"Unapproved URL: {url}")
        return None

    try:
        response = requests.get(
            url,
            timeout=20,
            allow_redirects=False,
        )

        if 300 <= response.status_code < 400:
            print(f"Redirect requires review: {url}")
            return None

        response.raise_for_status()

    except requests.RequestException as exc:
        print(f"Article retrieval failed: {exc}")
        return None

    text = trafilatura.extract(
        response.content,
        include_comments=False,
        include_tables=True,
    )

    if text:
        return ArticleText(text, TextKind.FULL_TEXT)

    # Press Corner fallback.
    if (
        parsed_url.hostname == "ec.europa.eu"
        and parsed_url.path.startswith("/commission/presscorner/")
    ):
        excerpt = BeautifulSoup(
            rss_summary, "html.parser"
        ).get_text(separator=" ", strip=True)

        if excerpt:
            return ArticleText(excerpt, TextKind.RSS_EXCERPT)

    print(f"No article text extracted: {url}")
    return None

def normalise_entry(
    # TODO: consider adding a type hint
    entry,
    asset_class: str,
    provider: str,
    feed_name: str,
    feed_retrieved_at: datetime,
) -> ArticleCandidate | None:

    title = entry.get("title")
    url = entry.get("link")
    published = entry.get("published_parsed")

    if not title or not url or published is None:
        # TODO: how much is title required?
        print("Entry missing required metadata")
        return None

    return ArticleCandidate(
        url=url,
        provider=provider,
        title=title,
        published_at=datetime.fromtimestamp(
            timegm(published), tz=UTC
        ),
        published_raw=entry.get("published"),
        feed_retrieved_at=feed_retrieved_at,
        candidate_asset_class=asset_class,
        feed_name=feed_name,
        rss_summary=entry.get("summary") or "",
    )

if __name__ == "__main__":
    inspect_feeds(date(2026, 12, 18))