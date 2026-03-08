"""Seed data — pre-configured cybersecurity RSS sources and default search keywords."""

import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.source import SourceRegistry
from app.models.keyword import SearchKeyword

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


# Default keywords that drive GDELT queries and crawler cyber-filtering
SEED_KEYWORDS = [
    # GDELT search queries — these are sent to the GDELT API
    {"keyword": "cybersecurity attack", "category": "gdelt_query"},
    {"keyword": "ransomware", "category": "gdelt_query"},
    {"keyword": "data breach", "category": "gdelt_query"},
    {"keyword": "cyber incident", "category": "gdelt_query"},
    {"keyword": "hacking critical infrastructure", "category": "gdelt_query"},
    # Cyber relevance filter — used to filter crawler/general articles
    {"keyword": "cyber", "category": "cyber_filter"},
    {"keyword": "hack", "category": "cyber_filter"},
    {"keyword": "breach", "category": "cyber_filter"},
    {"keyword": "ransomware", "category": "cyber_filter"},
    {"keyword": "malware", "category": "cyber_filter"},
    {"keyword": "phishing", "category": "cyber_filter"},
    {"keyword": "vulnerability", "category": "cyber_filter"},
    {"keyword": "exploit", "category": "cyber_filter"},
    {"keyword": "data leak", "category": "cyber_filter"},
    {"keyword": "ddos", "category": "cyber_filter"},
    {"keyword": "threat", "category": "cyber_filter"},
    {"keyword": "scam", "category": "cyber_filter"},
    {"keyword": "fraud", "category": "cyber_filter"},
    {"keyword": "security", "category": "cyber_filter"},
    {"keyword": "attack", "category": "cyber_filter"},
    {"keyword": "incident", "category": "cyber_filter"},
    {"keyword": "critical infrastructure", "category": "cyber_filter"},
    {"keyword": "dark web", "category": "cyber_filter"},
    {"keyword": "zero-day", "category": "cyber_filter"},
    {"keyword": "apt", "category": "cyber_filter"},
    # SG-specific filter keywords
    {"keyword": "singhealth", "category": "cyber_filter"},
    {"keyword": "csa", "category": "cyber_filter"},
    {"keyword": "pdpc", "category": "cyber_filter"},
    {"keyword": "data protection", "category": "cyber_filter"},
    {"keyword": "personal data", "category": "cyber_filter"},
    {"keyword": "online safety", "category": "cyber_filter"},
    {"keyword": "spf", "category": "cyber_filter"},
    {"keyword": "mindef", "category": "cyber_filter"},
    {"keyword": "smart nation", "category": "cyber_filter"},
]


async def seed_keywords(db: AsyncSession):
    """Insert seed keywords if they don't already exist."""
    for kw_data in SEED_KEYWORDS:
        result = await db.execute(
            select(SearchKeyword).where(
                SearchKeyword.keyword == kw_data["keyword"],
                SearchKeyword.category == kw_data["category"],
            )
        )
        if result.scalar_one_or_none():
            continue

        kw = SearchKeyword(
            keyword=kw_data["keyword"],
            category=kw_data["category"],
        )
        db.add(kw)

    await db.flush()
    logger.info("Keyword seeding complete.")
