"""Source registry model — tracks all monitored news sources and their trust tiers."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Boolean, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class TrustTier(str, enum.Enum):
    T1 = "T1"
    T2 = "T2"
    T3 = "T3"


class SourceRegion(str, enum.Enum):
    LOCAL = "local"
    APAC = "apac"
    GLOBAL = "global"


class SourceType(str, enum.Enum):
    MAINSTREAM = "mainstream"
    OFFICIAL = "official"
    VENDOR = "vendor"
    BLOG = "blog"
    SOCIAL = "social"


class FeedType(str, enum.Enum):
    API = "api"
    RSS = "rss"
    CRAWLER = "crawler"
    MANUAL = "manual"


class SourceRegistry(Base):
    __tablename__ = "source_registry"

    source_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    trust_tier: Mapped[str] = mapped_column(String(10), default="T2")
    region: Mapped[str] = mapped_column(String(20), default="global")
    source_type: Mapped[str] = mapped_column(String(20), default="mainstream")
    feed_type: Mapped[str] = mapped_column(String(20), default="rss")
    feed_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    poll_interval_seconds: Mapped[int] = mapped_column(Integer, default=300)
    last_polled_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    # Relationships
    documents = relationship("NormalizedDocument", back_populates="source")

    def __repr__(self):
        return f"<Source {self.name} ({self.trust_tier})>"
