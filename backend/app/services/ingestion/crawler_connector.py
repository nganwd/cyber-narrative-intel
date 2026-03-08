"""
Crawler connector — orchestrates site-specific scraping.

Uses:
  - site_scrapers.py: Discover article links from index pages
  - scraper_connector.py: Fetch + extract each article (Scrapling + Trafilatura)

This connector is invoked when you trigger ingestion for "crawler" feed_type sources.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry
from app.models.document import NormalizedDocument
from app.models.keyword import SearchKeyword
from app.services.ingestion.scraper_connector import scrape_article
from app.services.ner import extract_entities, entities_to_json
from app.services.dedup import compute_simhash, find_near_duplicate
from app.services.ingestion.site_scrapers import (
    discover_article_links,
    is_cyber_relevant,
    has_scraper,
    get_scraper_config,
    get_scraper_domains,
    set_cyber_keywords,
)

logger = logging.getLogger(__name__)


async def _refresh_cyber_keywords(db: AsyncSession):
    """Load active cyber_filter keywords from DB into the site_scrapers module."""
    result = await db.execute(
        select(SearchKeyword.keyword).where(
            SearchKeyword.category == "cyber_filter",
            SearchKeyword.is_active == True,
        )
    )
    keywords = [row[0] for row in result.all()]
    set_cyber_keywords(keywords)


async def ingest_crawled_source(
    db: AsyncSession,
    source: SourceRegistry,
    max_articles: int | None = None,
) -> int:
    """
    Crawl a single source: discover links → scrape each → store new articles.
    Returns count of new articles ingested.
    """
    domain = source.domain
    config = get_scraper_config(domain)

    if not config:
        logger.warning(f"No scraper config for {domain}, skipping.")
        return 0

    # Step 1: Discover article links from index pages
    logger.info(f"🕷️ Discovering articles from {domain}...")
    article_urls = discover_article_links(domain, max_links=max_articles)

    if not article_urls:
        logger.info(f"No article links discovered from {domain}")
        return 0

    # Step 2: Scrape each article
    total_new = 0
    stealthy = config.get("stealthy", False)
    filter_cyber = config.get("filter_cyber", True)

    for url in article_urls:
        # Check if already ingested
        existing = await db.execute(
            select(NormalizedDocument.doc_id).where(
                NormalizedDocument.canonical_url == url
            )
        )
        if existing.scalar_one_or_none():
            logger.debug(f"Already ingested: {url}")
            continue

        # Scrape article
        logger.info(f"📄 Scraping: {url}")
        article = scrape_article(url, stealthy=stealthy)

        if not article:
            logger.warning(f"Failed to scrape: {url}")
            continue

        # Filter by cyber relevance if needed
        if filter_cyber and not is_cyber_relevant(
            article["title"], article.get("text", "")
        ):
            logger.debug(f"Not cyber-relevant, skipping: {article['title'][:60]}")
            continue

        simhash_val = compute_simhash(article["title"], article.get("text"))
        dup_id = await find_near_duplicate(db, simhash_val)
        if dup_id:
            logger.debug(f"Near-duplicate of {dup_id}, skipping: {article['title'][:60]}")
            continue

        entities = extract_entities(article["title"], article.get("text"))

        doc = NormalizedDocument(
            canonical_url=article["canonical_url"],
            source_id=source.source_id,
            title=article["title"],
            text=article["text"],
            snippet=article["snippet"],
            author=article.get("author"),
            published_at=article.get("published_at"),
            content_hash=article["content_hash"],
            language=article.get("language", "en"),
            entities_json_text=entities_to_json(entities),
            simhash_value=simhash_val,
        )
        db.add(doc)
        total_new += 1
        logger.info(f"✅ Ingested: {article['title'][:60]}")

    # Update source polling timestamp
    source.last_polled_at = datetime.now(timezone.utc).isoformat()

    if total_new > 0:
        await db.flush()

    logger.info(f"🕷️ Crawl complete for {domain}: {total_new} new articles")
    return total_new


async def ingest_all_crawler_sources(db: AsyncSession) -> int:
    """
    Crawl ALL sources with feed_type='crawler'.
    Returns total count of new articles.
    """
    await _refresh_cyber_keywords(db)

    result = await db.execute(
        select(SourceRegistry).where(
            SourceRegistry.feed_type == "crawler",
            SourceRegistry.is_active == True,
        )
    )
    sources = result.scalars().all()
    total_new = 0

    for source in sources:
        if has_scraper(source.domain):
            count = await ingest_crawled_source(db, source)
            total_new += count
        else:
            logger.warning(
                f"Source {source.name} has feed_type=crawler but no scraper config"
            )

    logger.info(f"🕷️ All crawler ingestion complete: {total_new} new articles")
    return total_new


async def scrape_single_url(
    db: AsyncSession,
    url: str,
    source_id: str | None = None,
    stealthy: bool = False,
) -> dict | None:
    """
    Scrape a single URL on demand (e.g., user pastes a URL).
    If source_id is not provided, try to match the domain to a registered source.
    Returns the scraped article dict or None.
    """
    from urllib.parse import urlparse

    # Try to match source by domain
    if not source_id:
        domain = urlparse(url).netloc.replace("www.", "")
        result = await db.execute(
            select(SourceRegistry).where(SourceRegistry.domain == domain)
        )
        source = result.scalar_one_or_none()

        if not source:
            # Create an ad-hoc source entry
            source = SourceRegistry(
                name=domain,
                domain=domain,
                trust_tier="T3",
                region="global",
                source_type="mainstream",
                feed_type="manual",
            )
            db.add(source)
            await db.flush()
            await db.refresh(source)

        source_id = source.source_id

    # Check dedup
    existing = await db.execute(
        select(NormalizedDocument).where(NormalizedDocument.canonical_url == url)
    )
    if existing.scalar_one_or_none():
        return {"status": "duplicate", "url": url}

    # Scrape
    article = scrape_article(url, stealthy=stealthy)
    if not article:
        return None

    doc = NormalizedDocument(
        canonical_url=article["canonical_url"],
        source_id=source_id,
        title=article["title"],
        text=article["text"],
        snippet=article["snippet"],
        author=article.get("author"),
        published_at=article.get("published_at"),
        content_hash=article["content_hash"],
        language=article.get("language", "en"),
    )
    db.add(doc)
    await db.flush()

    return {
        "status": "ingested",
        "title": article["title"],
        "url": article["canonical_url"],
    }
