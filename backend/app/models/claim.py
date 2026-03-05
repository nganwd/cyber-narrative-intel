"""Claim ledger, claims, and evidence reference models."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class ClaimLedger(Base):
    __tablename__ = "claim_ledgers"

    claim_ledger_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    incident_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("incident_clusters.incident_id"), unique=True, nullable=False
    )
    last_conflict_check_at: Mapped[str | None] = mapped_column(String(50), nullable=True)

    incident = relationship("IncidentCluster", back_populates="claim_ledger")
    claims = relationship("Claim", back_populates="ledger", cascade="all, delete-orphan")


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    claim_ledger_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("claim_ledgers.claim_ledger_id"), nullable=False
    )
    claim_type: Mapped[str] = mapped_column(String(20), nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="unverified")
    confidence: Mapped[str] = mapped_column(String(10), default="low")
    first_seen_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )
    last_seen_at: Mapped[str] = mapped_column(
        String(50), default=lambda: datetime.now(timezone.utc).isoformat()
    )

    ledger = relationship("ClaimLedger", back_populates="claims")
    evidence_refs = relationship("EvidenceRef", back_populates="claim", cascade="all, delete-orphan")


class EvidenceRef(Base):
    __tablename__ = "evidence_refs"

    evidence_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    claim_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("claims.claim_id"), nullable=False
    )
    doc_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("normalized_documents.doc_id"), nullable=False
    )
    relationship_type: Mapped[str] = mapped_column(String(20), nullable=False)
    snippet: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    relevance_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    claim = relationship("Claim", back_populates="evidence_refs")
