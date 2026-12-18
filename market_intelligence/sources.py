FEEDS = {
    "rates": {
        "monetary_policy":
            "https://www.federalreserve.gov/feeds/press_monetary.xml",
        "banking_regulation":
            "https://www.federalreserve.gov/feeds/press_bcreg.xml",
        "other_announcements":
            "https://www.federalreserve.gov/feeds/press_other.xml",
        "speeches":
            "https://www.federalreserve.gov/feeds/speeches.xml",
        "testimony":
            "https://www.federalreserve.gov/feeds/testimony.xml",
    },
    "energy": {
        "dg_energy":
            "https://energy.ec.europa.eu/node/2/rss_en",
    },
}

FEED_PROVIDERS = {
    "www.federalreserve.gov": "Federal Reserve",
    "energy.ec.europa.eu": "European Commission – DG Energy",
}

APPROVED_HOSTS = {
    "www.federalreserve.gov",
    "energy.ec.europa.eu",
    "ec.europa.eu",
}