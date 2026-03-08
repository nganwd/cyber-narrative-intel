"""Pydantic schemas for API request/response serialization."""

from __future__ import annotations
from pydantic import BaseModel
from typing import Any


# ── Source schemas ──────────────────────────────────────────────

class SourceOut(BaseModel):
    source_id: str
    name: str
    domain: str
    trust_tier: str
    region: str
    source_type: str
    feed_type: str
    feed_url: str | None = None
    is_active: bool
    poll_interval_seconds: int
    last_polled_at: str | None = None

    class Config:
        from_attributes = True


class SourceCreate(BaseModel):
    name: str
    domain: str
    trust_tier: str = "T2"
    region: str = "global"
    source_type: str = "mainstream"
    feed_type: str = "rss"
    feed_url: str | None = None
    poll_interval_seconds: int = 300


# ── Document schemas ───────────────────────────────────────────

class DocumentOut(BaseModel):
    doc_id: str
    canonical_url: str
    title: str
    snippet: str | None = None
    language: str
    author: str | None = None
    published_at: str | None = None
    fetched_at: str
    entities_json: dict | None = None
    tags_json: dict | None = None
    incident_cluster_id: str | None = None
    cluster_confidence: float | None = None
    source: SourceOut | None = None

    class Config:
        from_attributes = True


class DocumentBrief(BaseModel):
    """Compact doc representation for lists."""
    doc_id: str
    title: str
    canonical_url: str
    snippet: str | None = None
    published_at: str | None = None
    source_name: str | None = None
    trust_tier: str | None = None
    region: str | None = None

    class Config:
        from_attributes = True


# ── Incident schemas ───────────────────────────────────────────

class IncidentOut(BaseModel):
    incident_id: str
    title: str
    status: str
    created_at: str
    last_material_change_at: str
    local_relevance_score: float
    strategic_relevance_score: float
    urgency_score: float
    confidence_score: float
    ambiguity_risk_score: float
    doc_count: int
    entities_json: dict | None = None
    summary_json: dict | None = None

    class Config:
        from_attributes = True


class IncidentDetail(IncidentOut):
    """Extended incident with documents list."""
    documents: list[DocumentBrief] = []


class IncidentCreate(BaseModel):
    title: str
    status: str = "emerging"


# ── Search keyword schemas ─────────────────────────────────────

class KeywordOut(BaseModel):
    keyword_id: str
    keyword: str
    category: str
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


class KeywordCreate(BaseModel):
    keyword: str
    category: str = "gdelt_query"
    is_active: bool = True


class KeywordUpdate(BaseModel):
    keyword: str | None = None
    category: str | None = None
    is_active: bool | None = None


# ── Pagination ────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    data: list[Any]
    page: int
    limit: int
    total: int


# ── Ingestion trigger ─────────────────────────────────────────

class IngestionTriggerResponse(BaseModel):
    status: str
    message: str
    items_fetched: int = 0
