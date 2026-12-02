from typing import Literal
from pydantic import BaseModel


class EvidenceLog(BaseModel):
    log_id: int
    dataset: str | None = None
    timestamp: str | None = None
    level: str | None = None
    component: str | None = None
    message: str
    source_file: str | None = None
    line_number: int | None = None
    raw_log: str | None = None


class InvestigationEvidenceResponse(BaseModel):
    investigation_id: int
    status: Literal["available", "not_recorded"]
    relevant_logs: list[EvidenceLog]
    context_logs: list[EvidenceLog]
