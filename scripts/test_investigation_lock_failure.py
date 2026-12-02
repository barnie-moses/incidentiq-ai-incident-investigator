
import threading
import time
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import Investigation
from backend.app.services.investigation_service import (
    run_investigation,
)


def test_investigation_lock_failure():
    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the test service fail?"

    graph_started = threading.Event()
    graph_calls = 0
    graph_calls_lock = threading.Lock()

    results = {}
    errors = {}

    def fake_graph_invoke(state):
        nonlocal graph_calls

        with graph_calls_lock:
            graph_calls += 1
            call_number = graph_calls

        if call_number == 1:
            graph_started.set()
            time.sleep(2)
            raise RuntimeError("Simulated LangGraph failure")

        return {
            "question": question,
            "dataset": dataset,
            "final_report": "Recovered investigation report.",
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
            errors[name] = error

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

            assert not thread_a.is_alive(), (
                "Request A did not finish"
            )
            assert not thread_b.is_alive(), (
                "Request B did not finish"
            )

        # Request A should fail.
        assert isinstance(
            errors.get("A"),
            RuntimeError,
        )

        assert str(errors["A"]) == (
            "Simulated LangGraph failure"
        )

        # Request B should recover successfully.
        assert "B" not in errors, (
            f"Request B failed: {errors.get('B')}"
        )

        assert "B" in results
        assert results["B"]["cache_hit"] is False
        assert results["B"]["cache_type"] == "miss"

        # One failed execution and one successful execution.
        assert graph_calls == 2

        with Session(engine) as db:
            investigations = db.scalars(
                select(Investigation).where(
                    Investigation.dataset == dataset
                )
            ).all()

            assert len(investigations) == 1
            assert investigations[0].cache_eligible is True

        print("Request A failed as expected:", True)
        print("Request B succeeded:", True)
        print("LangGraph executions:", graph_calls)
        print("Saved investigations:", 1)
        print("Lock recovery test passed!")

    finally:
        # Remove only records created by this test.
        with Session(engine) as db:
            investigations = db.scalars(
                select(Investigation).where(
                    Investigation.dataset == dataset
                )
            ).all()

            for investigation in investigations:
                db.delete(investigation)

            db.commit()


if __name__ == "__main__":
    test_investigation_lock_failure()
