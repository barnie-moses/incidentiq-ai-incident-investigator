from datetime import datetime, timezone
from sqlalchemy import Integer, String, Text, DateTime, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import UniqueConstraint
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy import Boolean
from pgvector.sqlalchemy import Vector

class Base(DeclarativeBase):
    pass


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column( Integer, primary_key=True)

    question: Mapped[str] = mapped_column( Text, nullable=False)

    normalized_question: Mapped[str] = mapped_column( Text, nullable=False, index=True)

    dataset: Mapped[str] = mapped_column( String(50), nullable=False, index=True)

    final_report: Mapped[str | None] = mapped_column( Text, nullable=True)

    grounding_verdict: Mapped[str | None] = mapped_column( String(30), nullable=True)

    is_grounded: Mapped[bool] = mapped_column( Boolean, nullable=False, default=False)

    verification_reason: Mapped[str | None] = mapped_column( Text, nullable=True)

    revision_count: Mapped[int] = mapped_column( Integer, nullable=False, default=0)

    relevant_log_count: Mapped[int] = mapped_column( Integer, nullable=False, default=0)

    context_log_count: Mapped[int] = mapped_column( Integer, nullable=False,default=0)

    unsupported_claims: Mapped[list] = mapped_column( JSON, nullable=False, default=list)

    missing_evidence: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list
    )

    evidence_fingerprint: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )

    cache_version: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="v1"
    )

    cache_eligible: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

class LogRecord(Base):
    __tablename__ = "log_records"

    __table_args__ = (
    UniqueConstraint(
        "dataset",
        "source_file",
        "line_number",
        name="uq_log_source_line"
    ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset: Mapped[str] = mapped_column(String(50), nullable=False)

    timestamp: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True), nullable=True
    )

    original_timestamp: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    node: Mapped[str | None] = mapped_column(String(255))
    component: Mapped[str | None] = mapped_column(Text)
    level: Mapped[str | None] = mapped_column(String(50))

    pid: Mapped[int | None] = mapped_column(Integer)
    tid: Mapped[int | None] = mapped_column(Integer)

    message: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str | None] = mapped_column(String(100))

    source_file: Mapped[str] = mapped_column(Text, nullable=False)

    line_number: Mapped[int] = mapped_column(Integer, nullable=False)

    raw_log: Mapped[str] = mapped_column(Text, nullable=False)

    parse_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="parsed"
    )

    extra_fields: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=dict
    )



class LogEmbedding(Base):
    __tablename__ = "log_embeddings"

    __table_args__ = (
        UniqueConstraint(
            "log_id",
            "model_name",
            name="uq_log_embedding_model"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    log_id: Mapped[int] = mapped_column(
        ForeignKey("log_records.id", ondelete="CASCADE"),
        nullable=False
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(384),
        nullable=False
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )


class InvestigationQuestionEmbedding(Base):
    __tablename__ = "investigation_question_embeddings"

    __table_args__ = (
        UniqueConstraint(
            "investigation_id",
            "model_name",
            name="uq_investigation_question_embedding_model"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    investigation_id: Mapped[int] = mapped_column(
        ForeignKey(
            "investigations.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    embedding: Mapped[list[float]] = mapped_column(
        Vector(384),
        nullable=False
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )


class InvestigationEvidence(Base):
    """Immutable evidence snapshot; absence distinguishes historical reports."""
    __tablename__ = "investigation_evidence"

    investigation_id: Mapped[int] = mapped_column(
        ForeignKey("investigations.id", ondelete="CASCADE"), primary_key=True
    )
    relevant_logs: Mapped[list] = mapped_column(JSON, nullable=False)
    context_logs: Mapped[list] = mapped_column(JSON, nullable=False)
