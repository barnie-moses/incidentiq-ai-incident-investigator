
from sqlalchemy.orm import Session

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.models import Investigation
from backend.app.services.semantic_cache_service import (
    find_similar_investigations,
)
from backend.app.services.question_equivalence_service import (
    validate_question_equivalence,
)


SIMILARITY_THRESHOLD = 0.90

def find_equivalent_candidate(
    question: str,
    candidates: list[dict],
) -> int | None:
    """
    Validate semantic similarity candidates without
    requiring a database session.

    Returns the matching investigation ID, or None.
    """

    for candidate in candidates:

        if candidate["similarity"] < SIMILARITY_THRESHOLD:
            continue

        validation = validate_question_equivalence(
            new_question=question,
            cached_question=candidate["question"],
        )

        if validation.equivalent:
            return candidate["investigation_id"]

    return None

def find_valid_semantic_cache(
    db: Session,
    question: str,
    dataset: str,
    evidence_fingerprint: str,
    cache_version: str = CACHE_VERSION,
) -> Investigation | None:

    candidates = find_similar_investigations(
        db=db,
        question=question,
        dataset=dataset,
        evidence_fingerprint=evidence_fingerprint,
        cache_version=cache_version,
        limit=5,
    )

    for candidate in candidates:

        similarity = candidate["similarity"]

        if similarity < SIMILARITY_THRESHOLD:
            continue

        validation = validate_question_equivalence(
            new_question=question,
            cached_question=candidate["question"],
        )

        if not validation.equivalent:
            continue

        investigation = db.get(
            Investigation,
            candidate["investigation_id"],
        )

        if investigation is not None:
            return investigation

    return None
