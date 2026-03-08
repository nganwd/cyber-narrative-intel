"""Ingestion API router — trigger RSS, GDELT, crawler, and single-URL ingestion."""

import logging
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import IngestionTriggerResponse
from app.services.ingestion.rss_connector import ingest_rss_sources
from app.services.ingestion.gdelt_connector import ingest_gdelt

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/ingestion", tags=["ingestion"])


class ScrapeUrlRequest(BaseModel):
    url: str
    stealthy: bool = False


@router.post("/rss", response_model=IngestionTriggerResponse)
async def trigger_rss_ingestion(db: AsyncSession = Depends(get_db)):
    """Trigger RSS feed polling for all active RSS sources."""
    count = await ingest_rss_sources(db)
    return IngestionTriggerResponse(
        status="success",
        message=f"RSS ingestion complete. {count} new articles.",
        items_fetched=count,
    )


@router.post("/gdelt", response_model=IngestionTriggerResponse)
async def trigger_gdelt_ingestion(db: AsyncSession = Depends(get_db)):
    """Trigger GDELT API fetch for cybersecurity queries."""
    count = await ingest_gdelt(db)
    return IngestionTriggerResponse(
        status="success",
        message=f"GDELT ingestion complete. {count} new articles.",
        items_fetched=count,
    )


@router.post("/crawler", response_model=IngestionTriggerResponse)
async def trigger_crawler_ingestion(db: AsyncSession = Depends(get_db)):
    """Trigger web crawling for all active crawler sources (CSA, Zaobao, ST)."""
    from app.services.ingestion.crawler_connector import ingest_all_crawler_sources

    count = await ingest_all_crawler_sources(db)
    return IngestionTriggerResponse(
        status="success",
        message=f"Crawler ingestion complete. {count} new articles.",
        items_fetched=count,
    )


@router.post("/scrape-url", response_model=IngestionTriggerResponse)
async def scrape_single_url_endpoint(
    body: ScrapeUrlRequest,
    db: AsyncSession = Depends(get_db),
):
    """Scrape a single URL on demand. Use stealthy=true for Cloudflare-protected pages."""
    from app.services.ingestion.scraper_connector import scrape_article

    article = scrape_article(body.url, stealthy=body.stealthy)

    if not article:
        return IngestionTriggerResponse(
            status="error",
            message=f"Failed to scrape {body.url}. The page may be unreachable or have no extractable content.",
            items_fetched=0,
        )

    # Check for duplicate
    from sqlalchemy import select
    from app.models.document import NormalizedDocument

    existing = await db.execute(
        select(NormalizedDocument.doc_id).where(
            NormalizedDocument.canonical_url == article["canonical_url"]
        )
    )
    if existing.scalar_one_or_none():
        return IngestionTriggerResponse(
            status="duplicate",
            message=f"Article already ingested: {article['title'][:80]}",
            items_fetched=0,
        )

    # Match source by domain or create ad-hoc
    from urllib.parse import urlparse

    domain = urlparse(body.url).netloc.replace("www.", "")
    from app.models.source import SourceRegistry

    result = await db.execute(
        select(SourceRegistry).where(SourceRegistry.domain == domain)
    )
    source = result.scalar_one_or_none()

    if not source:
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

    from app.services.ner import extract_entities, entities_to_json
    from app.services.dedup import compute_simhash, find_near_duplicate

    simhash_val = compute_simhash(article["title"], article.get("text"))
    dup_id = await find_near_duplicate(db, simhash_val)
    if dup_id:
        return IngestionTriggerResponse(
            status="near_duplicate",
            message=f"Near-duplicate of existing document {dup_id}: {article['title'][:80]}",
            items_fetched=0,
        )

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
    await db.flush()

    return IngestionTriggerResponse(
        status="success",
        message=f"Scraped and ingested: {article['title'][:80]}",
        items_fetched=1,
    )


@router.post("/all", response_model=IngestionTriggerResponse)
async def trigger_all_ingestion(db: AsyncSession = Depends(get_db)):
    """Trigger all ingestion methods: RSS + GDELT + Crawlers."""
    rss_count = await ingest_rss_sources(db)
    gdelt_count = await ingest_gdelt(db)

    # Crawler runs synchronously (Scrapling uses its own event loop)
    crawler_count = 0
    try:
        from app.services.ingestion.crawler_connector import ingest_all_crawler_sources
        crawler_count = await ingest_all_crawler_sources(db)
    except Exception as e:
        logger.error(f"Crawler ingestion failed: {e}")

    total = rss_count + gdelt_count + crawler_count
    return IngestionTriggerResponse(
        status="success",
        message=(
            f"All ingestion finished. {total} new articles "
            f"({rss_count} RSS, {gdelt_count} GDELT, {crawler_count} crawler)."
        ),
        items_fetched=total,
    )
