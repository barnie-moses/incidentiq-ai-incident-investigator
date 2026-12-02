from fastapi import APIRouter, HTTPException, Path
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError, TimeoutError as SQLAlchemyTimeoutError
from backend.app.db.database import engine
from backend.app.db.models import Investigation, InvestigationEvidence
from backend.app.schemas.evidence import InvestigationEvidenceResponse

router = APIRouter(tags=["Investigations"])


@router.get("/investigations/{investigation_id}/evidence", response_model=InvestigationEvidenceResponse)
def get_evidence(investigation_id: int = Path(ge=1)):
    try:
        with Session(engine) as db:
            if db.get(Investigation, investigation_id) is None:
                raise HTTPException(404, "Investigation not found")
            evidence = db.get(InvestigationEvidence, investigation_id)
            return InvestigationEvidenceResponse(
                investigation_id=investigation_id,
                status="available" if evidence is not None else "not_recorded",
                relevant_logs=evidence.relevant_logs if evidence is not None else [],
                context_logs=evidence.context_logs if evidence is not None else [],
            )
    except (OperationalError, SQLAlchemyTimeoutError) as error:
        raise HTTPException(503, "Evidence storage is temporarily unavailable.",
                            headers={"Retry-After": "5"}) from error
