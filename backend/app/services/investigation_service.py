
from typing import Any

from sqlalchemy.orm import Session

from backend.app.agents.graph import graph
from backend.app.agents.state import IncidentState
from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.database import engine
from backend.app.db.models import Investigation

from backend.app.services.dataset_lock_service import (
    acquire_dataset_shared_lock,
)
from backend.app.services.evidence_fingerprint_service import (
    generate_evidence_fingerprint,
)
from backend.app.services.investigation_history_service import (
    find_cached_investigation,
    save_investigation,
)
from backend.app.services.investigation_lock_service import (
    investigation_lock,
)
from backend.app.services.question_embedding_service import (
    save_question_embedding,
)
from backend.app.services.semantic_cache_service import (
    embed_question,
    find_similar_investigations,
)
from backend.app.services.semantic_cache_validator import (
    find_equivalent_candidate,
)


def _cached_response(
    question: str,
    dataset: str,
    cached: Investigation,
    cache_type: str,
) -> dict[str, Any]:
    """
    Convert a cached investigation into the response format.
    """
    return {
        "question": question,
        "dataset": dataset,
        "final_report": cached.final_report,
        "grounding_verdict": cached.grounding_verdict,
        "is_grounded": cached.is_grounded,
        "verification_reason": cached.verification_reason,
        "revision_count": cached.revision_count,
        "relevant_log_count": cached.relevant_log_count,
        "context_log_count": cached.context_log_count,
        "unsupported_claims": cached.unsupported_claims,
        "missing_evidence": cached.missing_evidence,
        "investigation_id": cached.id,
        "cache_hit": True,
        "cache_type": cache_type,
    }


def _valid_cached_investigation(
    cached: Investigation | None,
    dataset: str,
    fingerprint: str,
) -> bool:
    """
    Verify that an investigation is safe to reuse.
    """
    return (
        cached is not None
        and cached.dataset == dataset
        and cached.evidence_fingerprint == fingerprint
        and cached.cache_version == CACHE_VERSION
        and cached.cache_eligible is True
        and cached.is_grounded is True
        and cached.grounding_verdict == "grounded"
        and bool(cached.final_report)
    )


def _lookup_cache(
    question: str,
    dataset: str,
    query_embedding: list[float] | None,
) -> tuple[
    dict[str, Any] | None,
    str,
    list[dict],
]:
    """
    Check exact cache and optionally retrieve semantic candidates.

    Dataset shared locks protect the fingerprint
    and database cache queries.
    """

    with Session(engine) as db:
        acquire_dataset_shared_lock(db, dataset)

        fingerprint = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        cached = find_cached_investigation(
            db=db,
            question=question,
            dataset=dataset,
            evidence_fingerprint=fingerprint,
            cache_version=CACHE_VERSION,
        )

        if cached is not None:
            return (
                _cached_response(
                    question=question,
                    dataset=dataset,
                    cached=cached,
                    cache_type="exact",
                ),
                fingerprint,
                [],
            )

        candidates = []

        if query_embedding is not None:
            candidates = find_similar_investigations(
                db=db,
                question=question,
                dataset=dataset,
                evidence_fingerprint=fingerprint,
                cache_version=CACHE_VERSION,
                limit=5,
                query_embedding=query_embedding,
            )

        return None, fingerprint, candidates


def _revalidate_semantic_candidate(
    question: str,
    dataset: str,
    fingerprint: str,
    equivalent_id: int,
) -> dict[str, Any] | None:
    """
    Revalidate a semantic cache candidate
    against the current database evidence.
    """

    with Session(engine) as db:
        acquire_dataset_shared_lock(db, dataset)

        current_fingerprint = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        if current_fingerprint != fingerprint:
            return None

        cached = db.get(Investigation, equivalent_id)

        if _valid_cached_investigation(
            cached=cached,
            dataset=dataset,
            fingerprint=current_fingerprint,
        ):
            return _cached_response(
                question=question,
                dataset=dataset,
                cached=cached,
                cache_type="semantic",
            )

    return None


def run_investigation(
    question: str,
    dataset: str,
) -> dict[str, Any]:
    """
    Run an investigation or reuse a grounded report.

    Workflow:
        1. Exact cache lookup
        2. Semantic cache lookup
        3. Acquire investigation lock
        4. Recheck fingerprint and exact cache
        5. Run LangGraph if necessary
        6. Validate evidence and save investigation
        7. Save question embedding
        8. Release investigation lock

    Identical concurrent investigations are coordinated
    using a PostgreSQL session-level advisory lock.

    Dataset shared locks are held only during
    database evidence operations, not LangGraph.
    """

    query_embedding = None

    while True:

        # ----------------------------------------------
        # 1. Check exact cache first
        # ----------------------------------------------

        cached_response, fingerprint, _ = _lookup_cache(
            question=question,
            dataset=dataset,
            query_embedding=None,
        )

        if cached_response is not None:
            return cached_response

        # ----------------------------------------------
        # 2. Generate query embedding only when needed
        # ----------------------------------------------

        if query_embedding is None:
            query_embedding = embed_question(question)

        # ----------------------------------------------
        # 3. Check semantic cache
        # ----------------------------------------------

        cached_response, semantic_fingerprint, candidates = (
            _lookup_cache(
                question=question,
                dataset=dataset,
                query_embedding=query_embedding,
            )
        )

        if cached_response is not None:
            return cached_response

        equivalent_id = find_equivalent_candidate(
            question=question,
            candidates=candidates,
        )

        if equivalent_id is not None:
            semantic_response = _revalidate_semantic_candidate(
                question=question,
                dataset=dataset,
                fingerprint=semantic_fingerprint,
                equivalent_id=equivalent_id,
            )

            if semantic_response is not None:
                return semantic_response

        # Use the fingerprint from the most recent
        # cache lookup for investigation coordination.
        fingerprint = semantic_fingerprint

        # ----------------------------------------------
        # 4. Acquire investigation lock
        # ----------------------------------------------

        with investigation_lock(
            engine=engine,
            dataset=dataset,
            question=question,
            evidence_fingerprint=fingerprint,
            cache_version=CACHE_VERSION,
        ):

            # ------------------------------------------
            # 5. Recheck fingerprint and exact cache
            # ------------------------------------------

            with Session(engine) as db:
                acquire_dataset_shared_lock(db, dataset)

                fingerprint_now = generate_evidence_fingerprint(
                    db=db,
                    dataset=dataset,
                )

                if fingerprint_now != fingerprint:
                    # Evidence changed while waiting.
                    # Release the investigation lock
                    # and restart with fresh evidence.
                    continue

                cached = find_cached_investigation(
                    db=db,
                    question=question,
                    dataset=dataset,
                    evidence_fingerprint=fingerprint_now,
                    cache_version=CACHE_VERSION,
                )

                if cached is not None:
                    return _cached_response(
                        question=question,
                        dataset=dataset,
                        cached=cached,
                        cache_type="exact",
                    )

            # Dataset shared lock is now released.
            # Investigation lock remains held.

            fingerprint_before = fingerprint_now

            # ------------------------------------------
            # 6. Run LangGraph
            # ------------------------------------------

            initial_state = IncidentState(
                question=question,
                dataset=dataset,
            )

            result = graph.invoke(
                initial_state.model_dump()
            )

            # ------------------------------------------
            # 7. Validate evidence and save
            # ------------------------------------------

            with Session(engine) as db:
                acquire_dataset_shared_lock(db, dataset)

                fingerprint_after = generate_evidence_fingerprint(
                    db=db,
                    dataset=dataset,
                )

                evidence_unchanged = (
                    fingerprint_before == fingerprint_after
                )

                saved = save_investigation(
                    db=db,
                    result=result,
                    evidence_fingerprint=(
                        fingerprint_after
                        if evidence_unchanged
                        else None
                    ),
                )

                investigation_id = saved.id
                cache_eligible = saved.cache_eligible

                db.commit()

            # ------------------------------------------
            # 8. Save question embedding separately
            # ------------------------------------------

            if cache_eligible:
                try:
                    with Session(engine) as db:
                        save_question_embedding(
                            db=db,
                            investigation_id=investigation_id,
                        )
                        db.commit()

                except Exception as error:
                    print(
                        "Warning: Could not save question "
                        "embedding for investigation "
                        f"{investigation_id}: {error}"
                    )

            # ------------------------------------------
            # 9. Return investigation result
            # ------------------------------------------

            result["investigation_id"] = investigation_id
            result["cache_hit"] = False
            result["cache_type"] = "miss"

            return result

        # The investigation lock is released when
        # the context manager exits.
