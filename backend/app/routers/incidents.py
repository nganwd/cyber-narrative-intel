"""Incidents API router — CRUD and listing for incident clusters."""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.incident import IncidentCluster
from app.models.document import NormalizedDocument
from app.schemas import IncidentOut, IncidentDetail, IncidentCreate, DocumentBrief, PaginatedResponse

router = APIRouter(prefix="/api/v1/incidents", tags=["incidents"])


@router.get("/", response_model=PaginatedResponse)
async def list_incidents(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    status: str | None = Query(None),
    min_urgency: float | None = Query(None, ge=0, le=1),
    sort: str = Query("-urgency_score"),
    db: AsyncSession = Depends(get_db),
):
    """List incidents with pagination, filtering, and sorting."""
    query = select(IncidentCluster)

    if status:
        query = query.where(IncidentCluster.status == status)
    if min_urgency is not None:
        query = query.where(IncidentCluster.urgency_score >= min_urgency)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    sort_field = sort.lstrip("-")
    sort_desc = sort.startswith("-")
    sort_col = getattr(IncidentCluster, sort_field, IncidentCluster.urgency_score)
    query = query.order_by(desc(sort_col) if sort_desc else sort_col)
    query = query.offset((page - 1) * limit).limit(limit)

    result = await db.execute(query)
    incidents = result.scalars().all()

    return PaginatedResponse(
        data=[IncidentOut.model_validate(i) for i in incidents],
        page=page,
        limit=limit,
        total=total,
    )


@router.get("/{incident_id}", response_model=IncidentDetail)
async def get_incident(incident_id: str, db: AsyncSession = Depends(get_db)):
    """Get full incident detail including linked documents."""
    query = (
        select(IncidentCluster)
        .where(IncidentCluster.incident_id == incident_id)
        .options(selectinload(IncidentCluster.documents).selectinload(NormalizedDocument.source))
    )
    result = await db.execute(query)
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    doc_briefs = []
    for doc in incident.documents:
        doc_briefs.append(DocumentBrief(
            doc_id=doc.doc_id,
            title=doc.title,
            canonical_url=doc.canonical_url,
            snippet=doc.snippet,
            published_at=doc.published_at,
            source_name=doc.source.name if doc.source else None,
            trust_tier=doc.source.trust_tier if doc.source else None,
            region=doc.source.region if doc.source else None,
        ))

    incident_data = IncidentOut.model_validate(incident).model_dump()
    incident_data["documents"] = doc_briefs
    return IncidentDetail(**incident_data)


@router.patch("/{incident_id}/status")
async def update_incident_status(
    incident_id: str,
    status: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Update incident lifecycle status."""
    result = await db.execute(
        select(IncidentCluster).where(IncidentCluster.incident_id == incident_id)
    )
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    incident.status = status
    await db.flush()
    return {"status": "updated", "new_status": status}


@router.post("/", response_model=IncidentOut)
async def create_incident(body: IncidentCreate, db: AsyncSession = Depends(get_db)):
    """Manually create an incident cluster."""
    incident = IncidentCluster(title=body.title, status=body.status)
    db.add(incident)
    await db.flush()
    await db.refresh(incident)
    return IncidentOut.model_validate(incident)
