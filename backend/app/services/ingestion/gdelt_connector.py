"""GDELT connector — fetches recent cyber-related articles from GDELT GKG API."""

import hashlib
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry
from app.models.document import NormalizedDocument

logger = logging.getLogger(__name__)

GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"

CYBER_QUERIES = [
    "cybersecurity attack",
    "ransomware",
    "data breach",
    "cyber incident",
    "hacking critical infrastructure",
]


async def fetch_gdelt_articles(
    query: str,
    max_records: int = 50,
    timespan: str = "60min",
) -> list[dict]:
    """Fetch articles from GDELT DOC API for a given query."""
    params = {
        "query": query,
        "mode": "ArtList",
        "maxrecords": str(max_records),
        "timespan": timespan,
        "format": "json",
        "sort": "DateDesc",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(GDELT_DOC_API, params=params, follow_redirects=True)
            response.raise_for_status()
            data = response.json()
    except (httpx.HTTPError, Exception) as e:
        logger.error(f"GDELT fetch failed for query '{query}': {e}")
        return []

    articles = data.get("articles", [])
    results = []

    for art in articles:
        url = art.get("url", "").strip()
        title = art.get("title", "").strip()
        if not url or not title:
            continue

        published_at = None
        date_str = art.get("seendate", "")
        if date_str:
            try:
                published_at = datetime.strptime(date_str, "%Y%m%dT%H%M%SZ").replace(
                    tzinfo=timezone.utc
                ).isoformat()
            except ValueError:
                pass

        content_hash = hashlib.sha256(f"{url}:{title}".encode()).hexdigest()

        results.append({
            "canonical_url": url,
            "title": title,
            "snippet": title,
            "text": None,
            "published_at": published_at,
            "content_hash": content_hash,
            "language": (art.get("language", "English") or "en")[:10],
            "source_domain": art.get("domain", ""),
            "source_country": art.get("sourcecountry", ""),
        })

    return results


async def ensure_gdelt_source(db: AsyncSession) -> SourceRegistry:
    """Ensure a GDELT source exists in the registry."""
    result = await db.execute(
        select(SourceRegistry).where(SourceRegistry.domain == "gdeltproject.org")
    )
    source = result.scalar_one_or_none()

    if not source:
        source = SourceRegistry(
            name="GDELT Project",
            domain="gdeltproject.org",
            trust_tier="T2",
            region="global",
            source_type="mainstream",
            feed_type="api",
            feed_url=GDELT_DOC_API,
            poll_interval_seconds=900,
        )
        db.add(source)
        await db.flush()
        await db.refresh(source)

    return source


async def ingest_gdelt(db: AsyncSession) -> int:
    """Fetch articles from GDELT for all cyber queries. Returns count of new items."""
    source = await ensure_gdelt_source(db)
    total_new = 0

    for query in CYBER_QUERIES:
        logger.info(f"GDELT query: '{query}'")
        articles = await fetch_gdelt_articles(query, max_records=30, timespan="60min")

        for art in articles:
            existing = await db.execute(
                select(NormalizedDocument.doc_id).where(
                    NormalizedDocument.canonical_url == art["canonical_url"]
                )
            )
            if existing.scalar_one_or_none():
                continue

            doc = NormalizedDocument(
                canonical_url=art["canonical_url"],
                source_id=source.source_id,
                title=art["title"],
                text=art["text"],
                snippet=art["snippet"],
                published_at=art["published_at"],
                content_hash=art["content_hash"],
                language=art["language"][:10] if art["language"] else "en",
            )
            db.add(doc)
            total_new += 1

    source.last_polled_at = datetime.now(timezone.utc).isoformat()
    if total_new > 0:
        await db.flush()

    logger.info(f"GDELT ingestion complete: {total_new} new articles")
    return total_new
