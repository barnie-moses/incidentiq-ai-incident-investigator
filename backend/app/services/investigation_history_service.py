from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_
from backend.app.db.models import Investigation
from backend.app.core.cache_config import CACHE_VERSION


def normalize_question(question: str) -> str:
    """
    Normalize a question for exact-match caching.
    """
    return " ".join(question.lower().split())

def get_investigation_by_id(
    db: Session,
    investigation_id: int
) -> Investigation | None:
    """
    Retrieve a saved investigation using its ID.
    """

    return db.get(Investigation, investigation_id)

def find_cached_investigation(
    db: Session,
    question: str,
    dataset: str,
    evidence_fingerprint: str,
    cache_version: str = CACHE_VERSION
) -> Investigation | None:
    """
    Find a previously completed investigation
    that matches the question, dataset,
    evidence fingerprint, and cache version.
    """

    normalized = normalize_question(question)

    statement = (
        select(Investigation)
        .where(
            Investigation.normalized_question == normalized,
            Investigation.dataset == dataset,
            Investigation.evidence_fingerprint == evidence_fingerprint,
            Investigation.cache_version == cache_version,
            Investigation.cache_eligible.is_(True),
            Investigation.is_grounded.is_(True),
            Investigation.grounding_verdict == "grounded",
            Investigation.final_report.is_not(None)
        )
        .order_by(Investigation.created_at.desc())
        .limit(1)
    )

    return db.scalar(statement)

def save_investigation(
    db: Session,
    result: dict,
    evidence_fingerprint: str | None = None
) -> Investigation:
    """
    Save an investigation result to PostgreSQL.
    """

    investigation = Investigation(
        question=result["question"],
        normalized_question=normalize_question(
            result["question"]
        ),
        dataset=result["dataset"],
        final_report=result.get("final_report"),
        grounding_verdict=result.get("grounding_verdict"),
        is_grounded=result.get("is_grounded", False),
        verification_reason=result.get("verification_reason"),
        revision_count=result.get("revision_count", 0),
        relevant_log_count=len(
            result.get("relevant_logs") or []
        ),
        context_log_count=len(
            result.get("context_logs") or []
        ),
        unsupported_claims=result.get("unsupported_claims") or [],
        missing_evidence=result.get("missing_evidence") or [],
        evidence_fingerprint=evidence_fingerprint,
        cache_version=CACHE_VERSION,
        cache_eligible=(
            result.get("grounding_verdict") == "grounded"
            and result.get("is_grounded") is True
            and bool(result.get("final_report"))
            and evidence_fingerprint is not None
        )
    )



    db.add(investigation)
    db.flush()

    from backend.app.services.investigation_evidence_service import save_evidence
    save_evidence(db, investigation.id, result)
  

    return investigation


def list_investigations(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    dataset: str | None = None,
    status: str | None = None,
    search: str | None = None,
    sort_by: str = "created_at",
    order: str = "desc",
) -> tuple[list[dict], int]:
    """Read bounded summaries and the filtered count without loading reports."""
    filters = []
    if dataset is not None:
        filters.append(Investigation.dataset == dataset)
    if status == "unknown":
        filters.append(Investigation.grounding_verdict.is_(None))
    elif status is not None:
        filters.append(Investigation.grounding_verdict == status)
    if search and search.strip():
        # Treat LIKE wildcard characters as literal user text.
        filters.append(or_(
            Investigation.question.icontains(search.strip(), autoescape=True),
            Investigation.dataset.icontains(search.strip(), autoescape=True),
        ))

    columns = {
        "investigation_id": Investigation.id,
        "question": Investigation.question,
        "dataset": Investigation.dataset,
        "grounding_verdict": Investigation.grounding_verdict,
        "created_at": Investigation.created_at,
    }
    sort_column = columns[sort_by]
    sort_expression = sort_column.asc() if order == "asc" else sort_column.desc()
    tie_breaker = Investigation.id.asc() if order == "asc" else Investigation.id.desc()
    total = db.scalar(select(func.count()).select_from(Investigation).where(*filters))
    statement = (
        select(
            Investigation.id.label("investigation_id"),
            Investigation.question,
            Investigation.dataset,
            Investigation.grounding_verdict,
            Investigation.is_grounded,
            Investigation.created_at,
        )
        .where(*filters)
        .order_by(sort_expression.nulls_last(), tie_breaker)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [dict(row) for row in db.execute(statement).mappings()], total or 0
