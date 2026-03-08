"""RSS feed connector — polls configured RSS feeds and ingests articles."""

import hashlib
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry
from app.models.document import NormalizedDocument
from app.services.ner import extract_entities, entities_to_json
from app.services.dedup import compute_simhash, find_near_duplicate

logger = logging.getLogger(__name__)


async def fetch_rss_feed(feed_url: str) -> list[dict]:
    """Fetch and parse an RSS feed, returning normalized entries."""
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(feed_url, follow_redirects=True)
            response.raise_for_status()
    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch RSS feed {feed_url}: {e}")
        return []

    feed = feedparser.parse(response.text)
    entries = []

    for entry in feed.entries:
        published_at = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc).isoformat()
        elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
            published_at = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc).isoformat()

        canonical_url = entry.get("link", "").strip()
        if not canonical_url:
            continue

        parsed = urlparse(canonical_url)
        canonical_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

        title = entry.get("title", "").strip()
        summary = entry.get("summary", "").strip()
        content = ""
        if hasattr(entry, "content") and entry.content:
            content = entry.content[0].get("value", "")

        hash_input = f"{canonical_url}:{title}"
        content_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        snippet = summary[:1000] if summary else (content[:1000] if content else "")

        entries.append({
            "canonical_url": canonical_url,
            "title": title,
            "text": content or summary,
            "snippet": snippet,
            "published_at": published_at,
            "content_hash": content_hash,
            "author": entry.get("author", None),
            "language": "en",
        })

    return entries


async def ingest_rss_sources(db: AsyncSession) -> int:
    """Poll all active RSS sources and ingest new articles. Returns count of new items."""
    result = await db.execute(
        select(SourceRegistry).where(
            SourceRegistry.feed_type == "rss",
            SourceRegistry.is_active == True,
            SourceRegistry.feed_url.isnot(None),
        )
    )
    sources = result.scalars().all()
    total_new = 0

    for source in sources:
        logger.info(f"Polling RSS: {source.name} ({source.feed_url})")
        entries = await fetch_rss_feed(source.feed_url)

        for entry in entries:
            existing = await db.execute(
                select(NormalizedDocument.doc_id).where(
                    NormalizedDocument.canonical_url == entry["canonical_url"]
                )
            )
            if existing.scalar_one_or_none():
                continue

            simhash_val = compute_simhash(entry["title"], entry["text"])
            dup_id = await find_near_duplicate(db, simhash_val)
            if dup_id:
                logger.debug(f"Near-duplicate of {dup_id}, skipping: {entry['title'][:60]}")
                continue

            entities = extract_entities(entry["title"], entry["text"])

            doc = NormalizedDocument(
                canonical_url=entry["canonical_url"],
                source_id=source.source_id,
                title=entry["title"],
                text=entry["text"],
                snippet=entry["snippet"],
                published_at=entry["published_at"],
                content_hash=entry["content_hash"],
                author=entry["author"],
                language=entry["language"],
                entities_json_text=entities_to_json(entities),
                simhash_value=simhash_val,
            )
            db.add(doc)
            total_new += 1

        source.last_polled_at = datetime.now(timezone.utc).isoformat()

    if total_new > 0:
        await db.flush()
    logger.info(f"RSS ingestion complete: {total_new} new articles from {len(sources)} sources")
    return total_new
