
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.db.models import Base
from backend.app.services.investigation_history_service import (
    save_investigation,
    get_investigation_by_id,
)


def test_investigation_persistence():
    database_url = os.environ.get("TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "TEST_DATABASE_URL must point to a separate test database."
        )

    if database_url.rsplit("/", 1)[-1].split("?", 1)[0] != "incidentiq_test":
        raise RuntimeError(
            "Integration tests must use the incidentiq_test database."
        )

    engine = create_engine(database_url)

    # Create tables in the test database.
    Base.metadata.create_all(engine)

    result = {
        "question": "Why did the ZooKeeper server stop?",
        "dataset": "Zookeeper",
        "final_report": "The server stopped unexpectedly.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by the test evidence.",
        "revision_count": 0,
        "relevant_logs": [{"log_id": i, "dataset": "Zookeeper", "message": f"Fixture log {i}"} for i in [1, 2]],
        "context_logs": [{"log_id": i, "dataset": "Zookeeper", "message": f"Fixture log {i}"} for i in [3, 4, 5]],
        "unsupported_claims": [],
        "missing_evidence": [],
    }

    try:
        with Session(engine) as db:
            investigation = save_investigation(
                db=db,
                result=result,
                evidence_fingerprint="test-fingerprint",
            )

            investigation_id = investigation.id
            assert investigation_id is not None

            db.commit()

        # Retrieve using a new database session.
        with Session(engine) as db:
            saved = get_investigation_by_id(
                db=db,
                investigation_id=investigation_id,
            )

            assert saved is not None
            assert saved.question == result["question"]
            assert saved.dataset == "Zookeeper"
            assert saved.final_report == result["final_report"]
            assert saved.is_grounded is True
            assert saved.grounding_verdict == "grounded"
            assert saved.relevant_log_count == 2
            assert saved.context_log_count == 3
            assert saved.cache_eligible is True

        print("Investigation persistence test passed!")

    finally:
        # Remove only the record created by this test.
        if "investigation_id" in locals():
            with Session(engine) as db:
                saved = db.get(
                    __import__(
                        "backend.app.db.models",
                        fromlist=["Investigation"],
                    ).Investigation,
                    investigation_id,
                )

                if saved is not None:
                    db.delete(saved)
                    db.commit()

        engine.dispose()


if __name__ == "__main__":
    test_investigation_persistence()
