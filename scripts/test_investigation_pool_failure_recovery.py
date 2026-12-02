
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.database import DATABASE_URL
from backend.app.services.investigation_lock_service import (
    investigation_lock,
)
from backend.app.services import investigation_service


def test_investigation_pool_failure_recovery():
    test_engine = create_engine(
        DATABASE_URL,
        pool_size=1,
        max_overflow=0,
        pool_timeout=0.5,
        pool_pre_ping=True,
    )

    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the service fail?"
    fingerprint = "pool_failure_recovery_fingerprint"

    results = {
        "graph_executions": 0,
        "saved_investigations": 0,
    }

    def mock_lookup_cache(
        question,
        dataset,
        query_embedding,
    ):
        return None, fingerprint, []

    def mock_find_cached(*args, **kwargs):
        return None

    def mock_fingerprint(*args, **kwargs):
        return fingerprint

    def mock_graph_invoke(*args, **kwargs):
        results["graph_executions"] += 1

        return {
            "question": question,
            "dataset": dataset,
            "final_report": "Mock investigation report",
            "grounding_verdict": "grounded",
            "is_grounded": True,
        }

    def mock_save_investigation(*args, **kwargs):
        results["saved_investigations"] += 1
        raise AssertionError(
            "Saving should not occur in this test"
        )

    try:
        with (
            patch.object(
                investigation_service,
                "engine",
                test_engine,
            ),
            patch.object(
                investigation_service,
                "_lookup_cache",
                side_effect=mock_lookup_cache,
            ),
            patch.object(
                investigation_service,
                "embed_question",
                return_value=[0.0] * 384,
            ),
            patch.object(
                investigation_service,
                "find_equivalent_candidate",
                return_value=None,
            ),
            patch.object(
                investigation_service,
                "generate_evidence_fingerprint",
                side_effect=mock_fingerprint,
            ),
            patch.object(
                investigation_service,
                "find_cached_investigation",
                side_effect=mock_find_cached,
            ),
            patch.object(
                investigation_service,
                "graph",
            ) as mock_graph,
            patch.object(
                investigation_service,
                "save_investigation",
                side_effect=mock_save_investigation,
            ),
        ):
            mock_graph.invoke.side_effect = mock_graph_invoke

            # The investigation lock takes the only
            # connection in the test pool.
            #
            # The next database operation inside
            # run_investigation() should time out.
            try:
                investigation_service.run_investigation(
                    question=question,
                    dataset=dataset,
                )

            except SQLAlchemyTimeoutError:
                results["pool_timeout"] = True

            # After the failed investigation, the
            # advisory lock should have been released.
            with investigation_lock(
                engine=test_engine,
                dataset=dataset,
                question=question,
                evidence_fingerprint=fingerprint,
                cache_version=CACHE_VERSION,
                timeout_seconds=2,
            ):
                results["lock_reacquired"] = True

        assert results.get("pool_timeout") is True
        assert results.get("lock_reacquired") is True
        assert results["graph_executions"] == 0
        assert results["saved_investigations"] == 0

        print("Pool timeout triggered:", True)
        print("Investigation lock released:", True)
        print(
            "LangGraph executions:",
            results["graph_executions"],
        )
        print(
            "Save attempts:",
            results["saved_investigations"],
        )
        print(
            "\nInvestigation pool failure recovery test passed!"
        )

    finally:
        test_engine.dispose()


if __name__ == "__main__":
    test_investigation_pool_failure_recovery()
