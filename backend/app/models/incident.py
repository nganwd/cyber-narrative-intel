"""Incident cluster model — the primary decision unit for the comms team."""

import uuid
import json
from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class IncidentCluster(Base):
    __tablename__ = "incident_clusters"

    incident_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="emerging")
    created_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )
    last_material_change_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    # Scoring
    local_relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    strategic_relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    urgency_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    ambiguity_risk_score: Mapped[float] = mapped_column(Float, default=0.0)

    # Document count (denormalized for query speed)
    doc_count: Mapped[int] = mapped_column(Integer, default=0)

    # Extracted entities and summaries stored as JSON text
    entities_json_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_json_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    documents = relationship("NormalizedDocument", back_populates="incident_cluster")
    claim_ledger = relationship("ClaimLedger", back_populates="incident", uselist=False)

    @property
    def entities_json(self):
        if self.entities_json_text:
            return json.loads(self.entities_json_text)
        return None

    @property
    def summary_json(self):
        if self.summary_json_text:
            return json.loads(self.summary_json_text)
        return None

    def __repr__(self):
        return f"<Incident {self.title[:60]} [{self.status}]>"
