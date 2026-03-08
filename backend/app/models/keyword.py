"""Search keyword model — user-managed keywords that drive ingestion and filtering."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class SearchKeyword(Base):
    __tablename__ = "search_keywords"

    keyword_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    keyword: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    def __repr__(self):
        return f"<Keyword '{self.keyword}' [{self.category}]>"
