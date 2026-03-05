"""
Scraper connector — two-stage pipeline:
  1. Scrapling: Fetch pages (handles anti-bot, JS rendering, sessions)
  2. Trafilatura: Extract clean article text + metadata from HTML

This connector is used for sources that don't have RSS feeds (e.g., CSA, Zaobao, Straits Times).
"""

import hashlib
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse, urljoin

import trafilatura
from scrapling import Fetcher, StealthyFetcher
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry
from app.models.document import NormalizedDocument

logger = logging.getLogger(__name__)


def fetch_page(url: str, stealthy: bool = False) -> str | None:
    """
    Fetch a page using Scrapling.
    - stealthy=False: Fast HTTP fetch (Fetcher) — for public pages
    - stealthy=True: Headless browser (StealthyFetcher) — for Cloudflare / JS-heavy pages
    """
    try:
        if stealthy:
            page = StealthyFetcher.fetch(url, headless=True, network_idle=True)
        else:
            page = Fetcher.fetch(url)

        if page and page.status == 200:
            return page.html_content
        else:
            status = page.status if page else "no response"
            logger.warning(f"Scrapling fetch {url}: status {status}")
            return None
    except Exception as e:
        logger.error(f"Scrapling fetch failed for {url}: {e}")
        return None


def extract_article(html: str, url: str) -> dict | None:
    """
    Extract clean article text + metadata from raw HTML using Trafilatura.
    Returns dict with title, text, author, date, etc., or None on failure.
    """
    try:
        result = trafilatura.bare_extraction(
            html,
            url=url,
            include_comments=False,
            include_tables=True,
            include_images=False,
            include_links=False,
            favor_recall=True,  # Prefer including more text (important for comms)
            with_metadata=True,
        )

        if not result or not result.get("text"):
            logger.warning(f"Trafilatura extraction returned no text for {url}")
            return None

        published_at = None
        if result.get("date"):
            try:
                published_at = datetime.strptime(
                    result["date"], "%Y-%m-%d"
                ).replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                published_at = result["date"]

        return {
            "title": result.get("title", "").strip(),
            "text": result.get("text", "").strip(),
            "author": result.get("author"),
            "published_at": published_at,
            "language": result.get("language", "en"),
            "description": result.get("description", ""),
            "sitename": result.get("sitename", ""),
            "categories": result.get("categories", ""),
            "tags": result.get("tags", ""),
        }
    except Exception as e:
        logger.error(f"Trafilatura extraction failed for {url}: {e}")
        return None


def scrape_article(url: str, stealthy: bool = False) -> dict | None:
    """
    Full pipeline: fetch page with Scrapling → extract with Trafilatura.
    Returns a ready-to-ingest article dict, or None on failure.
    """
    html = fetch_page(url, stealthy=stealthy)
    if not html:
        return None

    article = extract_article(html, url)
    if not article or not article.get("title"):
        return None

    # Canonicalize URL
    parsed = urlparse(url)
    canonical_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

    # Content hash for dedup
    content_hash = hashlib.sha256(
        f"{canonical_url}:{article['title']}".encode()
    ).hexdigest()

    snippet = (article.get("description") or article["text"][:500]).strip()

    return {
        "canonical_url": canonical_url,
        "title": article["title"],
        "text": article["text"],
        "snippet": snippet[:1000],
        "author": article.get("author"),
        "published_at": article.get("published_at"),
        "content_hash": content_hash,
        "language": article.get("language", "en"),
    }


def enrich_with_full_text(url: str, stealthy: bool = False) -> dict | None:
    """
    Fetch a URL and extract full article text.
    Used to enrich RSS articles that only have a snippet.
    Returns the extracted fields or None on failure.
    """
    html = fetch_page(url, stealthy=stealthy)
    if not html:
        return None

    article = extract_article(html, url)
    if not article:
        return None

    return {
        "text": article["text"],
        "author": article.get("author"),
        "language": article.get("language", "en"),
    }
