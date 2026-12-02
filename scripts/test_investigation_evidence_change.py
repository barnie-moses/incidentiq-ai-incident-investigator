
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import Investigation, LogRecord
from backend.app.services.dataset_lock_service import (
    acquire_dataset_exclusive_lock,
)
from backend.app.services.investigation_service import (
    run_investigation,
)


def test_investigation_evidence_change():
    dataset = f"test_{uuid4().hex[:12]}"
    question = "What caused the test incident?"

    investigation_id = None
    log_id = None

    try:
        # 1. Create isolated test evidence.
        with Session(engine) as db:
            log = LogRecord(
                dataset=dataset,
                message="Original test event",
                source_file="integration_test.log",
                line_number=1,
                raw_log="Original test event",
                parse_status="parsed",
                extra_fields={},
            )
            db.add(log)
            db.commit()
            log_id = log.id

        # 2. Simulate LangGraph.
        def fake_graph_invoke(state):
            # This happens after the investigation
            # has calculated its first fingerprint.
            with Session(engine) as db:
                acquire_dataset_exclusive_lock(
                    db, dataset
                )

                log = db.get(LogRecord, log_id)
                log.message = "Changed test event"
                db.commit()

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

        # 3. Run the real investigation service,
        # replacing only external AI operations.
        with (
            patch(
                "backend.app.services.investigation_service.embed_question",
                return_value=[0.0] * 384,
            ),
            patch(
                "backend.app.services.investigation_service.graph.invoke",
                side_effect=fake_graph_invoke,
            ),
        ):
            result = run_investigation(
                question=question,
                dataset=dataset,
            )

        investigation_id = result["investigation_id"]

        # 4. Verify the committed investigation.
        with Session(engine) as db:
            saved = db.get(
                Investigation, investigation_id
            )

            assert saved is not None
            assert saved.is_grounded is True
            assert saved.evidence_fingerprint is None
            assert saved.cache_eligible is False

            print("Investigation saved:", True)
            print("Investigation ID:", saved.id)
            print("Grounded:", saved.is_grounded)
            print(
                "Evidence fingerprint:",
                saved.evidence_fingerprint,
            )
            print("Cache eligible:", saved.cache_eligible)

        print(
            "\nInvestigation evidence-change test passed!"
        )

    finally:
        # 5. Clean up only records created by this test.
        with Session(engine) as db:
            acquire_dataset_exclusive_lock(
                db, dataset
            )

            if investigation_id is not None:
                saved = db.get(
                    Investigation, investigation_id
                )
                if saved is not None:
                    db.delete(saved)

            if log_id is not None:
                log = db.get(LogRecord, log_id)
                if log is not None:
                    db.delete(log)

            db.commit()


if __name__ == "__main__":
    test_investigation_evidence_change()
