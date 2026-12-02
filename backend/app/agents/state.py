
from pydantic import BaseModel, Field
from typing import Literal



class IncidentState(BaseModel):
    # User input
    question: str

    dataset: str | None = None

    # Retrieved incident evidence
    relevant_logs: list[dict] = Field(default_factory=list)
    uncertain_logs: list[dict] = Field(default_factory=list)
    rejected_logs: list[dict] = Field(default_factory=list)
    context_logs: list[dict] = Field(default_factory=list)

    # Investigation
    investigation: str | None = None

    # Answer verification
    is_grounded: bool | None = None
    verification_reason: str | None = None

    # Final response
    final_report: str | None = None



    grounding_verdict: Literal[
        "grounded",
        "partially_grounded",
        "not_grounded"
    ] | None = None

    unsupported_claims: list[str] = Field(default_factory=list)

    missing_evidence: list[str] = Field(default_factory=list)

    revision_count: int = 0

