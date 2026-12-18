from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

import trafilatura


SAMPLE_URLS = {
    "fed_press_release":
        "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm",
    "fed_speech":
        "https://www.federalreserve.gov/newsevents/speech/bowman20261216a.htm",
    "fed_testimony":
        "https://www.federalreserve.gov/newsevents/testimony/bowman20261215a.htm",
    "dg_energy":
        "https://energy.ec.europa.eu/news/sustainability-certification-renewables-commission-launches-call-feedback-revision-rules-2026-12-17_en",
    "ec_press_corner":
        "https://ec.europa.eu/commission/presscorner/detail/en/jp_26_2862",
}

APPROVED_HOSTS = {
    "www.federalreserve.gov",
    "energy.ec.europa.eu",
    "ec.europa.eu",
}


def inspect_articles():
    for name, url in SAMPLE_URLS.items():
        print(f"\n{name.upper()}")

        parsed_url = urlparse(url)

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname not in APPROVED_HOSTS
        ):
            print("Unapproved URL")
            continue

        try:
            response = requests.get(
                url,
                timeout=20,
                allow_redirects=False,
            )

            if response.is_redirect:
                print("Redirect:", response.headers.get("Location"))
                continue

            response.raise_for_status()

        except requests.RequestException as exc:
            print(f"Retrieval failed: {exc}")
            continue

        soup = BeautifulSoup(response.content, "html.parser")

        print("\nBEAUTIFUL SOUP")

        print("Page title:", soup.title.get_text(strip=True) if soup.title else None)

        for selector in ("main", "article", "#article", '[role="main"]'):
            element = soup.select_one(selector)

            if element is not None:
                text = element.get_text(separator=" ", strip=True)

                print(f"\nSelector: {selector}")
                print(f"Characters: {len(text)}")
                print(f"Preview: {text[:500]}")

        text = trafilatura.extract(
            response.content,
            include_comments=False,
            include_tables=True,
        )

        print("\nTRAFILATURA")

        if text:
            print(f"Characters: {len(text)}")
            print(f"Preview: {text[:500]}")
        else:
            print("No text extracted")


if __name__ == "__main__":
    inspect_articles()