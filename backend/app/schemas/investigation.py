
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class InvestigationRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=5,
        description="Question about the incident",
    )

    dataset: str = Field(
        ...,
        min_length=1,
        description="Log dataset to investigate",
    )


class InvestigationResponse(BaseModel):
    question: str
    dataset: str

    final_report: str | None = None

    grounding_verdict: str | None = None
    is_grounded: bool = False
    verification_reason: str | None = None

    revision_count: int = 0

    relevant_log_count: int = 0
    context_log_count: int = 0

    unsupported_claims: list[str] = Field(
        default_factory=list
    )

    missing_evidence: list[str] = Field(
        default_factory=list
    )

    investigation_id: int | None = None

    # Cache metadata
    cache_hit: bool = False
    cache_type: Literal["exact", "semantic", "miss"] | None = None


HistoryStatus = Literal["grounded", "partially_grounded", "not_grounded", "unknown"]
HistorySort = Literal["created_at", "question", "dataset", "grounding_verdict", "investigation_id"]
HistoryOrder = Literal["asc", "desc"]


class InvestigationHistoryItem(BaseModel):
    investigation_id: int
    question: str
    dataset: str
    grounding_verdict: str | None
    is_grounded: bool
    created_at: datetime


class InvestigationHistoryResponse(BaseModel):
    records: list[InvestigationHistoryItem]
    total: int
    page: int
    page_size: int
