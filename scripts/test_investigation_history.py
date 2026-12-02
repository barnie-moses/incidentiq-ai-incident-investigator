
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import Investigation
from backend.app.services.investigation_history_service import (
    save_investigation,
    normalize_question,
)


def test_save_investigation():

    sample_result = {
        "question": "What caused a connection timeout?",
        "dataset": "Zookeeper",
        "final_report": (
            "The ZooKeeper session expired after "
            "exceeding the 10000ms timeout. "
            "The underlying root cause is unknown."
        ),
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by log evidence.",
        "revision_count": 0,
        "relevant_logs": [
            {"log_id": 31275},
            {"log_id": 31331}
        ],
        "context_logs": [
            {"log_id": 31276}
        ],
        "unsupported_claims": [],
        "missing_evidence": [],
    }

    # Step 1: Save and commit the investigation.
    with Session(engine) as db:
        saved = save_investigation(
            db=db,
            result=sample_result,
        )

        investigation_id = saved.id

        # The caller is now responsible for committing.
        db.commit()

        print("Saved investigation ID:", investigation_id)

    # Step 2: Verify persistence in a new session.
    with Session(engine) as db:
        retrieved = db.get(
            Investigation,
            investigation_id,
        )

        assert retrieved is not None
        assert retrieved.question == sample_result["question"]
        assert retrieved.dataset == "Zookeeper"
        assert retrieved.relevant_log_count == 2
        assert retrieved.context_log_count == 1

        # No fingerprint means caching must be disabled.
        assert retrieved.cache_eligible is False

        assert retrieved.normalized_question == (
            normalize_question(sample_result["question"])
        )

        print("Investigation saved and retrieved successfully!")
        print("Cache eligible:", retrieved.cache_eligible)


if __name__ == "__main__":
    test_save_investigation()
    print("\nInvestigation history test passed!")
