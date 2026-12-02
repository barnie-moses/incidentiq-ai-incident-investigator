
import logging

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.exc import (
    OperationalError,
    TimeoutError as SQLAlchemyTimeoutError,
)
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.schemas.investigation import (
    HistoryStatus,
    HistorySort,
    HistoryOrder,
    InvestigationHistoryResponse,
    InvestigationRequest,
    InvestigationResponse,
)
from backend.app.services.dataset_service import (
    get_available_datasets,
)
from backend.app.services.investigation_history_service import (
    get_investigation_by_id,
    list_investigations,
)
from backend.app.services.investigation_lock_service import (
    InvestigationLockTimeoutError,
)
def run_investigation(*, question: str, dataset: str):
    # Model loading belongs to POST execution, not API startup/read-only routes.
    from backend.app.services.investigation_service import run_investigation as run
    return run(question=question, dataset=dataset)



logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/investigations",
    tags=["Investigations"],
)


def build_investigation_response(
    result: dict,
) -> InvestigationResponse:
    """
    Convert investigation results into an API response.

    Supports both new investigations and cached results.
    """

    relevant_log_count = result.get("relevant_log_count")

    if relevant_log_count is None:
        relevant_log_count = len(
            result.get("relevant_logs") or []
        )

    context_log_count = result.get("context_log_count")

    if context_log_count is None:
        context_log_count = len(
            result.get("context_logs") or []
        )

    return InvestigationResponse(
        investigation_id=result.get("investigation_id"),
        question=result["question"],
        dataset=result["dataset"],
        final_report=result.get("final_report"),
        grounding_verdict=result.get("grounding_verdict"),

        # Ensure None is never passed as a boolean.
        is_grounded=result.get("is_grounded") is True,

        verification_reason=result.get("verification_reason"),
        revision_count=result.get("revision_count", 0),
        relevant_log_count=relevant_log_count,
        context_log_count=context_log_count,
        unsupported_claims=result.get("unsupported_claims") or [],
        missing_evidence=result.get("missing_evidence") or [],
        cache_hit=result.get("cache_hit", False),
        cache_type=result.get("cache_type"),
    )


@router.post(
    "",
    response_model=InvestigationResponse,
)
def create_investigation(
    request: InvestigationRequest,
) -> InvestigationResponse:
    """
    Validate the dataset, then run an investigation
    or return a cached report.
    """

    try:
        # Get available datasets from PostgreSQL.
        available_datasets = get_available_datasets()

        # Reject datasets that do not exist.
        if request.dataset not in available_datasets:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Invalid dataset.",
                    "dataset": request.dataset,
                    "available_datasets": available_datasets,
                },
            )

        # Run the investigation only for valid datasets.
        result = run_investigation(
            question=request.question,
            dataset=request.dataset,
        )

    except InvestigationLockTimeoutError as error:
        logger.warning(
            "Investigation lock timeout for dataset %s: %s",
            request.dataset,
            error,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The investigation is currently busy. "
                "Please try again shortly."
            ),
            headers={"Retry-After": "5"},
        ) from error

    except SQLAlchemyTimeoutError as error:
        logger.error(
            "Database connection pool timeout: %s",
            error,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The database is temporarily busy. "
                "Please try again shortly."
            ),
            headers={"Retry-After": "5"},
        ) from error

    except OperationalError as error:
        logger.exception(
            "Database operational error while investigating dataset %s",
            request.dataset,
        )

        raise HTTPException(
            status_code=503,
            detail="The database is temporarily unavailable.",
            headers={"Retry-After": "5"},
        ) from error

    return build_investigation_response(result)


@router.get("", response_model=InvestigationHistoryResponse)
def retrieve_investigation_history(
    page: int = Query(1, ge=1, le=1_000_000),
    page_size: int = Query(20, ge=1, le=100),
    dataset: str | None = Query(None, min_length=1, max_length=50),
    status: HistoryStatus | None = Query(None),
    search: str | None = Query(None, max_length=500),
    sort_by: HistorySort = Query("created_at"),
    order: HistoryOrder = Query("desc"),
) -> InvestigationHistoryResponse:
    """Browse saved investigations; total reflects all active filters."""
    try:
        with Session(engine) as db:
            records, total = list_investigations(
                db, page=page, page_size=page_size, dataset=dataset,
                status=status, search=search, sort_by=sort_by, order=order,
            )
            return InvestigationHistoryResponse(
                records=records, total=total, page=page, page_size=page_size,
            )
    except (SQLAlchemyTimeoutError, OperationalError) as error:
        logger.exception("Database unavailable while listing investigation history")
        raise HTTPException(
            status_code=503,
            detail="The database is temporarily unavailable.",
            headers={"Retry-After": "5"},
        ) from error


@router.get(
    "/{investigation_id}",
    response_model=InvestigationResponse,
)
def retrieve_investigation(
    investigation_id: int,
) -> InvestigationResponse:
    """
    Retrieve a previously saved investigation.
    """

    try:
        with Session(engine) as db:
            investigation = get_investigation_by_id(
                db=db,
                investigation_id=investigation_id,
            )

            if investigation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Investigation not found",
                )

            
            return build_investigation_response({
                "investigation_id": investigation.id,
                "question": investigation.question,
                "dataset": investigation.dataset,
                "final_report": investigation.final_report,
                "grounding_verdict": investigation.grounding_verdict,
                "is_grounded": investigation.is_grounded,
                "verification_reason": investigation.verification_reason,
                "revision_count": investigation.revision_count,
                "relevant_log_count": investigation.relevant_log_count,
                "context_log_count": investigation.context_log_count,
                "unsupported_claims": investigation.unsupported_claims,
                "missing_evidence": investigation.missing_evidence,
                "cache_hit": False,
                "cache_type": None,
            })


    except SQLAlchemyTimeoutError as error:
        logger.error(
            "Database timeout retrieving investigation %s: %s",
            investigation_id,
            error,
        )

        raise HTTPException(
            status_code=503,
            detail="The database is temporarily busy.",
            headers={"Retry-After": "5"},
        ) from error

    except OperationalError as error:
        logger.exception(
            "Database operational error retrieving investigation %s",
            investigation_id,
        )

        raise HTTPException(
            status_code=503,
            detail="The database is temporarily unavailable.",
            headers={"Retry-After": "5"},
        ) from error
