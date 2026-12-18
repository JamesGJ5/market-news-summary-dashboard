from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .schemas import ArticleCandidate


LONDON = ZoneInfo("Europe/London")
BRUSSELS = ZoneInfo("Europe/Brussels")
REPORTING_CUTOFF = time(5, 0)


def reporting_window(
    reporting_date: date,
) -> tuple[datetime, datetime]:

    start = datetime.combine(
        reporting_date - timedelta(days=1),
        REPORTING_CUTOFF,
        tzinfo=LONDON,
    )

    end = datetime.combine(
        reporting_date,
        REPORTING_CUTOFF,
        tzinfo=LONDON,
    )

    return start.astimezone(UTC), end.astimezone(UTC)


def is_in_reporting_window(
    candidate: ArticleCandidate,
    reporting_date: date,
) -> bool:

    # DG Energy appears to provide publication dates rather than precise
    # timestamps. Recover the original Brussels calendar date and include
    # articles published on the day preceding the reporting date.
    if candidate.feed_name == "dg_energy":
        publication_date = candidate.published_at.astimezone(
            BRUSSELS
        ).date()

        return publication_date == reporting_date - timedelta(days=1)

    start, end = reporting_window(reporting_date)

    return start <= candidate.published_at < end