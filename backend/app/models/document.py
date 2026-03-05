"""Normalized document model — canonical representation of an ingested article."""

import uuid
import json
from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, BigInteger, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class NormalizedDocument(Base):
    __tablename__ = "normalized_documents"

    doc_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    canonical_url: Mapped[str] = mapped_column(
        String(2048), unique=True, nullable=False, index=True
    )
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("source_registry.source_id"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    snippet: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en")
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    fetched_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    simhash_value: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # Extracted metadata stored as JSON text
    entities_json_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags_json_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Cluster assignment
    incident_cluster_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("incident_clusters.incident_id"),
        nullable=True,
        index=True,
    )
    cluster_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Relationships
    source = relationship("SourceRegistry", back_populates="documents")
    incident_cluster = relationship("IncidentCluster", back_populates="documents")

    @property
    def entities_json(self):
        if self.entities_json_text:
            return json.loads(self.entities_json_text)
        return None

    @property
    def tags_json(self):
        if self.tags_json_text:
            return json.loads(self.tags_json_text)
        return None

    def __repr__(self):
        return f"<Doc {self.title[:60]}>"
