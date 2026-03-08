"""
CYBERNARRATIVE — Cyber Incident Narrative Intelligence Platform
FastAPI application entry point.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db, async_session
from app.routers import incidents, documents, sources, ingestion, keywords
from app.services.seed_data import seed_sources, seed_keywords

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: initialize DB and seed data on startup."""
    logger.info("🚀 CYBERNARRATIVE starting up...")

    # Initialize database tables
    await init_db()
    logger.info("✅ Database initialized")

    # Seed default sources and keywords
    async with async_session() as session:
        await seed_sources(session)
        await seed_keywords(session)
        await session.commit()
    logger.info("✅ Sources and keywords seeded")

    yield

    logger.info("👋 CYBERNARRATIVE shutting down...")


app = FastAPI(
    title="CYBERNARRATIVE API",
    description="Cyber Incident Narrative Intelligence & Comms Decision-Support Platform",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(incidents.router)
app.include_router(documents.router)
app.include_router(sources.router)
app.include_router(ingestion.router)
app.include_router(keywords.router)


@app.get("/")
async def root():
    return {
        "name": "CYBERNARRATIVE",
        "version": "0.1.0",
        "description": "Cyber Incident Narrative Intelligence Platform",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
