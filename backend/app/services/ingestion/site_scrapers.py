"""
Site-specific scrapers — crawl configs for sources without RSS feeds.

Each scraper knows:
  - Which index/listing pages to crawl
  - How to extract article links from listing pages
  - Whether to use stealthy mode (for Cloudflare/anti-bot)
  - How to filter for relevant content (cybersecurity keywords from DB)
"""

import logging
from urllib.parse import urljoin
from scrapling import Fetcher, StealthyFetcher

logger = logging.getLogger(__name__)

# Fallback if DB keywords haven't been loaded yet
_DEFAULT_CYBER_KEYWORDS = [
    "cyber", "hack", "breach", "ransomware", "malware", "phishing",
    "vulnerability", "exploit", "data leak", "ddos", "threat",
    "security", "attack", "incident",
]

# Module-level cache, refreshed by load_cyber_keywords_from_db()
_cyber_keywords: list[str] = list(_DEFAULT_CYBER_KEYWORDS)


def set_cyber_keywords(keywords: list[str]):
    """Update the in-memory keyword list (called before each crawl cycle)."""
    global _cyber_keywords
    if keywords:
        _cyber_keywords = keywords
    else:
        _cyber_keywords = list(_DEFAULT_CYBER_KEYWORDS)


def is_cyber_relevant(title: str, text: str = "") -> bool:
    """Check if article title/text contains cybersecurity keywords."""
    combined = f"{title} {text}".lower()
    return any(kw in combined for kw in _cyber_keywords)


# ── Site scraper configs ────────────────────────────────────

SITE_SCRAPERS = {
    "csa.gov.sg": {
        "name": "CSA Singapore",
        "index_urls": [
            "https://www.csa.gov.sg/alerts-advisories",
            "https://www.csa.gov.sg/news-events",
        ],
        "stealthy": False,
        "link_selector": "a[href*='/alerts-advisories/'], a[href*='/news-events/']",
        "base_url": "https://www.csa.gov.sg",
        "filter_cyber": False,  # Everything from CSA is cyber-relevant
        "max_articles": 20,
    },
    "straitstimes.com": {
        "name": "The Straits Times",
        "index_urls": [
            "https://www.straitstimes.com/tech",
            "https://www.straitstimes.com/singapore",
        ],
        "stealthy": True,  # Cloudflare protected
        "link_selector": "a[href*='/tech/'], a[href*='/singapore/']",
        "base_url": "https://www.straitstimes.com",
        "filter_cyber": True,  # Filter for cyber-related articles only
        "max_articles": 15,
    },
    "zaobao.com.sg": {
        "name": "Lianhe Zaobao",
        "index_urls": [
            "https://www.zaobao.com.sg/news/singapore",
            "https://www.zaobao.com.sg/news/sea",
        ],
        "stealthy": True,  # May have anti-bot
        "link_selector": "a[href*='/news/']",
        "base_url": "https://www.zaobao.com.sg",
        "filter_cyber": True,
        "max_articles": 15,
    },
}


def discover_article_links(
    domain: str,
    max_links: int | None = None,
) -> list[str]:
    """
    Crawl a site's index page(s) and extract article links.
    Returns a list of absolute URLs to individual article pages.
    """
    config = SITE_SCRAPERS.get(domain)
    if not config:
        logger.warning(f"No scraper config for domain: {domain}")
        return []

    max_links = max_links or config.get("max_articles", 20)
    fetcher = StealthyFetcher if config["stealthy"] else Fetcher
    article_links = set()

    for index_url in config["index_urls"]:
        try:
            logger.info(f"Crawling index: {index_url}")
            page = fetcher.fetch(index_url, headless=True, network_idle=True) if config["stealthy"] else fetcher.fetch(index_url)

            if not page or page.status != 200:
                logger.warning(f"Failed to fetch index {index_url}: status {page.status if page else 'none'}")
                continue

            # Extract links using CSS selector
            links = page.css(config["link_selector"])
            for link in links:
                href = link.attrib.get("href", "")
                if not href or href.startswith("#") or href.startswith("javascript:"):
                    continue

                # Build absolute URL
                full_url = urljoin(config["base_url"], href)

                # Skip non-article links (homepages, category pages, etc.)
                path = full_url.split(config["base_url"])[-1] if config["base_url"] in full_url else ""
                if path.count("/") < 2:
                    continue  # Too shallow — probably a category page

                article_links.add(full_url)

                if len(article_links) >= max_links:
                    break

        except Exception as e:
            logger.error(f"Error crawling index {index_url}: {e}")
            continue

    logger.info(f"Discovered {len(article_links)} article links from {domain}")
    return list(article_links)[:max_links]


def get_scraper_domains() -> list[str]:
    """Return all domains that have scraper configs."""
    return list(SITE_SCRAPERS.keys())


def has_scraper(domain: str) -> bool:
    """Check if a domain has a scraper config."""
    return domain in SITE_SCRAPERS


def get_scraper_config(domain: str) -> dict | None:
    """Get the scraper config for a domain."""
    return SITE_SCRAPERS.get(domain)
