"""Seed data — pre-configured cybersecurity RSS sources."""

import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry

logger = logging.getLogger(__name__)

# Curated cybersecurity & local SG news sources
SEED_SOURCES = [
    # ── Global T1 (cybersecurity-focused) ──────────────────
    {
        "name": "The Hacker News",
        "domain": "thehackernews.com",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "mainstream",
        "feed_url": "https://feeds.feedburner.com/TheHackersNews",
    },
    {
        "name": "Krebs on Security",
        "domain": "krebsonsecurity.com",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "vendor",
        "feed_url": "https://krebsonsecurity.com/feed/",
    },
    {
        "name": "BleepingComputer",
        "domain": "bleepingcomputer.com",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "mainstream",
        "feed_url": "https://www.bleepingcomputer.com/feed/",
    },
    {
        "name": "Dark Reading",
        "domain": "darkreading.com",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "mainstream",
        "feed_url": "https://www.darkreading.com/rss.xml",
    },
    {
        "name": "SecurityWeek",
        "domain": "securityweek.com",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "mainstream",
        "feed_url": "https://www.securityweek.com/feed/",
    },
    # ── Local SG (mainstream news) ─────────────────────────
    {
        "name": "CNA (Channel NewsAsia)",
        "domain": "channelnewsasia.com",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "mainstream",
        "feed_url": "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511",
    },
    {
        "name": "The Straits Times",
        "domain": "straitstimes.com",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "mainstream",
        "feed_type": "crawler",
        "feed_url": None,
    },
    {
        "name": "Mothership",
        "domain": "mothership.sg",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "mainstream",
        "feed_url": "https://mothership.sg/feed/",
    },
    {
        "name": "Lianhe Zaobao",
        "domain": "zaobao.com.sg",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "mainstream",
        "feed_type": "crawler",
        "feed_url": None,
    },
    {
        "name": "TODAY (Mediacorp)",
        "domain": "todayonline.com",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "mainstream",
        "feed_url": "https://www.todayonline.com/rss",
    },
    # ── Local SG (official) ────────────────────────────────
    {
        "name": "CSA Singapore",
        "domain": "csa.gov.sg",
        "trust_tier": "T1",
        "region": "local",
        "source_type": "official",
        "feed_type": "crawler",
        "feed_url": None,
    },
    # ── Official (international) ───────────────────────────
    {
        "name": "CISA Advisories",
        "domain": "cisa.gov",
        "trust_tier": "T1",
        "region": "global",
        "source_type": "official",
        "feed_url": "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    },
    # ── Vendor blogs ───────────────────────────────────────
    {
        "name": "Recorded Future Blog",
        "domain": "recordedfuture.com",
        "trust_tier": "T2",
        "region": "global",
        "source_type": "vendor",
        "feed_url": "https://www.recordedfuture.com/feed",
    },
    {
        "name": "Mandiant Blog",
        "domain": "mandiant.com",
        "trust_tier": "T2",
        "region": "global",
        "source_type": "vendor",
        "feed_url": "https://www.mandiant.com/resources/blog/rss.xml",
    },
]


async def seed_sources(db: AsyncSession):
    """Insert seed sources if they don't already exist."""
    for src_data in SEED_SOURCES:
        result = await db.execute(
            select(SourceRegistry).where(SourceRegistry.domain == src_data["domain"])
        )
        if result.scalar_one_or_none():
            continue

        # Determine feed type: explicit > has feed_url > manual
        feed_type = src_data.get("feed_type")
        if not feed_type:
            feed_type = "rss" if src_data["feed_url"] else "manual"

        source = SourceRegistry(
            name=src_data["name"],
            domain=src_data["domain"],
            trust_tier=src_data["trust_tier"],
            region=src_data["region"],
            source_type=src_data["source_type"],
            feed_type=feed_type,
            feed_url=src_data["feed_url"],
            is_active=(src_data["feed_url"] is not None) or (feed_type == "crawler"),
            poll_interval_seconds=300,
        )
        db.add(source)
        logger.info(f"Seeded source: {src_data['name']}")

    await db.flush()
    logger.info("Source seeding complete.")
