
import threading
import time
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import (
    Investigation,
    InvestigationQuestionEmbedding,
)
from backend.app.services.investigation_service import (
    run_investigation,
)


def test_single_flight():
    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the test connection time out?"

    graph_started = threading.Event()
    graph_calls = 0
    graph_calls_lock = threading.Lock()

    results = {}
    errors = []

    def fake_graph_invoke(state):
        nonlocal graph_calls

        with graph_calls_lock:
            graph_calls += 1

        graph_started.set()
        time.sleep(2)

        return {
            "question": question,
            "dataset": dataset,
            "final_report": "Simulated grounded report.",
            "grounding_verdict": "grounded",
            "is_grounded": True,
            "verification_reason": "Test verification",
            "revision_count": 0,
            "relevant_logs": [],
            "context_logs": [],
            "unsupported_claims": [],
            "missing_evidence": [],
        }

    def run_request(name):
        try:
            results[name] = run_investigation(
                question=question,
                dataset=dataset,
            )
        except Exception as error:
            errors.append(error)

    try:
        with (
            patch(
                "backend.app.services.investigation_service.embed_question",
                return_value=[0.0] * 384,
            ),
            patch(
                "backend.app.services.investigation_service.graph.invoke",
                side_effect=fake_graph_invoke,
            ),
            patch(
                "backend.app.services.investigation_service.save_question_embedding",
            ),
        ):
            thread_a = threading.Thread(
                target=run_request,
                args=("A",),
            )
            thread_b = threading.Thread(
                target=run_request,
                args=("B",),
            )

            thread_a.start()

            assert graph_started.wait(timeout=15), (
                "Request A did not start LangGraph"
            )

            thread_b.start()

            thread_a.join(timeout=30)
            thread_b.join(timeout=30)

            assert not thread_a.is_alive()
            assert not thread_b.is_alive()
            assert not errors, f"Request errors: {errors}"

        assert graph_calls == 1, (
            f"Expected 1 LangGraph call, got {graph_calls}"
        )

        assert results["A"]["cache_hit"] is False
        assert results["B"]["cache_hit"] is True

        assert (
            results["A"]["investigation_id"]
            == results["B"]["investigation_id"]
        )

        print("LangGraph executions:", graph_calls)
        print("Request A cache hit:", results["A"]["cache_hit"])
        print("Request B cache hit:", results["B"]["cache_hit"])
        print(
            "Same investigation ID:",
            results["A"]["investigation_id"]
            == results["B"]["investigation_id"],
        )

        print("\nSingle-flight investigation test passed!")

    finally:
        # Delete only investigations belonging to
        # this unique temporary test dataset.
        with Session(engine) as db:
            investigations = db.scalars(
                select(Investigation).where(
                    Investigation.dataset == dataset
                )
            ).all()

            ids = [item.id for item in investigations]

            if ids:
                embeddings = db.scalars(
                    select(InvestigationQuestionEmbedding).where(
                        InvestigationQuestionEmbedding.investigation_id.in_(ids)
                    )
                ).all()

                for embedding in embeddings:
                    db.delete(embedding)

                for investigation in investigations:
                    db.delete(investigation)

            db.commit()


if __name__ == "__main__":
    test_single_flight()
