from fastapi import APIRouter
from pydantic import BaseModel
from backend.app.core.config import settings
from backend.app.core.investigation_defaults import (
    TOP_K, CANDIDATE_K, CONTEXT_WINDOW, RETRIEVAL_METHOD,
)

router = APIRouter(tags=["Configuration"])


class InvestigationConfiguration(BaseModel):
    model: str
    retrieval_method: str
    top_k: int
    candidate_k: int
    context_window: int


@router.get("/configuration", response_model=InvestigationConfiguration)
def get_configuration():
    # Explicit allowlist: never serialize Settings or environment variables.
    return InvestigationConfiguration(
        model=settings.LLM_MODEL, retrieval_method=RETRIEVAL_METHOD,
        top_k=TOP_K, candidate_k=CANDIDATE_K, context_window=CONTEXT_WINDOW,
    )
