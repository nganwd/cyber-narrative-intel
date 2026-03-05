"""Documents API router — search and manage normalized documents."""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.document import NormalizedDocument
from app.schemas import DocumentOut, DocumentBrief, PaginatedResponse

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.get("/", response_model=PaginatedResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    search: str | None = Query(None),
    source_id: str | None = Query(None),
    sort: str = Query("-published_at"),
    db: AsyncSession = Depends(get_db),
):
    """List/search documents with pagination."""
    query = select(NormalizedDocument).options(selectinload(NormalizedDocument.source))

    if search:
        query = query.where(NormalizedDocument.title.ilike(f"%{search}%"))
    if source_id:
        query = query.where(NormalizedDocument.source_id == source_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    sort_field = sort.lstrip("-")
    sort_desc = sort.startswith("-")
    sort_col = getattr(NormalizedDocument, sort_field, NormalizedDocument.published_at)
    query = query.order_by(desc(sort_col) if sort_desc else sort_col)
    query = query.offset((page - 1) * limit).limit(limit)

    result = await db.execute(query)
    docs = result.scalars().all()

    return PaginatedResponse(
        data=[DocumentOut.model_validate(d) for d in docs],
        page=page,
        limit=limit,
        total=total,
    )


@router.get("/by-incident/{incident_id}", response_model=PaginatedResponse)
async def list_documents_by_incident(
    incident_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List all documents linked to an incident cluster."""
    query = (
        select(NormalizedDocument)
        .where(NormalizedDocument.incident_cluster_id == incident_id)
        .options(selectinload(NormalizedDocument.source))
        .order_by(desc(NormalizedDocument.published_at))
    )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    docs = result.scalars().all()

    briefs = []
    for doc in docs:
        briefs.append(DocumentBrief(
            doc_id=doc.doc_id,
            title=doc.title,
            canonical_url=doc.canonical_url,
            snippet=doc.snippet,
            published_at=doc.published_at,
            source_name=doc.source.name if doc.source else None,
            trust_tier=doc.source.trust_tier if doc.source else None,
            region=doc.source.region if doc.source else None,
        ))

    return PaginatedResponse(data=briefs, page=page, limit=limit, total=total)


@router.get("/{doc_id}", response_model=DocumentOut)
async def get_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    """Get full document detail."""
    query = (
        select(NormalizedDocument)
        .where(NormalizedDocument.doc_id == doc_id)
        .options(selectinload(NormalizedDocument.source))
    )
    result = await db.execute(query)
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentOut.model_validate(doc)
