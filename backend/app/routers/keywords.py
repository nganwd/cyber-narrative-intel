"""Keywords API router — manage search keywords that drive ingestion."""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.keyword import SearchKeyword
from app.schemas import KeywordOut, KeywordCreate, KeywordUpdate

router = APIRouter(prefix="/api/v1/keywords", tags=["keywords"])

VALID_CATEGORIES = {"gdelt_query", "cyber_filter", "ner_threat_actor", "ner_attack_type"}


@router.get("/", response_model=list[KeywordOut])
async def list_keywords(
    category: str | None = Query(None, description="Filter by category"),
    is_active: bool | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List all search keywords, optionally filtered by category or active status."""
    query = select(SearchKeyword)
    if category:
        query = query.where(SearchKeyword.category == category)
    if is_active is not None:
        query = query.where(SearchKeyword.is_active == is_active)

    result = await db.execute(query.order_by(SearchKeyword.category, SearchKeyword.keyword))
    return [KeywordOut.model_validate(k) for k in result.scalars().all()]


@router.post("/", response_model=KeywordOut)
async def create_keyword(body: KeywordCreate, db: AsyncSession = Depends(get_db)):
    """Add a new search keyword."""
    if body.category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category '{body.category}'. Must be one of: {', '.join(sorted(VALID_CATEGORIES))}",
        )

    existing = await db.execute(
        select(SearchKeyword).where(
            SearchKeyword.keyword == body.keyword,
            SearchKeyword.category == body.category,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Keyword '{body.keyword}' already exists in category '{body.category}'")

    kw = SearchKeyword(
        keyword=body.keyword,
        category=body.category,
        is_active=body.is_active,
    )
    db.add(kw)
    await db.flush()
    await db.refresh(kw)
    return KeywordOut.model_validate(kw)


@router.post("/batch", response_model=list[KeywordOut])
async def create_keywords_batch(
    keywords: list[KeywordCreate],
    db: AsyncSession = Depends(get_db),
):
    """Add multiple keywords at once. Skips duplicates."""
    created = []
    for body in keywords:
        if body.category not in VALID_CATEGORIES:
            continue

        existing = await db.execute(
            select(SearchKeyword).where(
                SearchKeyword.keyword == body.keyword,
                SearchKeyword.category == body.category,
            )
        )
        if existing.scalar_one_or_none():
            continue

        kw = SearchKeyword(
            keyword=body.keyword,
            category=body.category,
            is_active=body.is_active,
        )
        db.add(kw)
        created.append(kw)

    if created:
        await db.flush()
        for kw in created:
            await db.refresh(kw)

    return [KeywordOut.model_validate(k) for k in created]


@router.patch("/{keyword_id}", response_model=KeywordOut)
async def update_keyword(
    keyword_id: str,
    body: KeywordUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a keyword (change text, category, or active status)."""
    result = await db.execute(
        select(SearchKeyword).where(SearchKeyword.keyword_id == keyword_id)
    )
    kw = result.scalar_one_or_none()
    if not kw:
        raise HTTPException(status_code=404, detail="Keyword not found")

    if body.keyword is not None:
        kw.keyword = body.keyword
    if body.category is not None:
        if body.category not in VALID_CATEGORIES:
            raise HTTPException(status_code=400, detail=f"Invalid category '{body.category}'")
        kw.category = body.category
    if body.is_active is not None:
        kw.is_active = body.is_active

    await db.flush()
    await db.refresh(kw)
    return KeywordOut.model_validate(kw)


@router.delete("/{keyword_id}")
async def delete_keyword(keyword_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a keyword."""
    result = await db.execute(
        select(SearchKeyword).where(SearchKeyword.keyword_id == keyword_id)
    )
    kw = result.scalar_one_or_none()
    if not kw:
        raise HTTPException(status_code=404, detail="Keyword not found")

    await db.delete(kw)
    await db.flush()
    return {"status": "deleted", "keyword_id": keyword_id}
