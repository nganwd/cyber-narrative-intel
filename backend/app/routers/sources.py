"""Sources API router — manage the source registry."""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.source import SourceRegistry
from app.schemas import SourceOut, SourceCreate

router = APIRouter(prefix="/api/v1/sources", tags=["sources"])


@router.get("/", response_model=list[SourceOut])
async def list_sources(
    trust_tier: str | None = Query(None),
    region: str | None = Query(None),
    is_active: bool | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List all registered sources, optionally filtered."""
    query = select(SourceRegistry)
    if trust_tier:
        query = query.where(SourceRegistry.trust_tier == trust_tier)
    if region:
        query = query.where(SourceRegistry.region == region)
    if is_active is not None:
        query = query.where(SourceRegistry.is_active == is_active)

    result = await db.execute(query.order_by(SourceRegistry.name))
    return [SourceOut.model_validate(s) for s in result.scalars().all()]


@router.post("/", response_model=SourceOut)
async def create_source(body: SourceCreate, db: AsyncSession = Depends(get_db)):
    """Register a new source."""
    source = SourceRegistry(
        name=body.name,
        domain=body.domain,
        trust_tier=body.trust_tier,
        region=body.region,
        source_type=body.source_type,
        feed_type=body.feed_type,
        feed_url=body.feed_url,
        poll_interval_seconds=body.poll_interval_seconds,
    )
    db.add(source)
    await db.flush()
    await db.refresh(source)
    return SourceOut.model_validate(source)


@router.get("/{source_id}", response_model=SourceOut)
async def get_source(source_id: str, db: AsyncSession = Depends(get_db)):
    """Get source detail."""
    result = await db.execute(
        select(SourceRegistry).where(SourceRegistry.source_id == source_id)
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return SourceOut.model_validate(source)
