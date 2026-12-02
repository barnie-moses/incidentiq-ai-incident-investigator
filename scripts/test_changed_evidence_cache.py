
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import Investigation
from backend.app.services.investigation_history_service import (
    save_investigation,
)


def test_changed_evidence_cache():

    result = {
        "question": "Test evidence change cache eligibility",
        "dataset": "Zookeeper",
        "final_report": "This is a grounded test report.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Test verification",
        "revision_count": 0,
        "relevant_logs": [],
        "context_logs": [],
        "unsupported_claims": [],
        "missing_evidence": [],
    }

    # Simulate the investigation detecting changed evidence.
    with Session(engine) as db:
        saved = save_investigation(
            db=db,
            result=result,
            evidence_fingerprint=None,
        )

        investigation_id = saved.id

        # Commit so we can verify persistence independently.
        db.commit()

    # Verify the saved record in a new session.
    with Session(engine) as db:
        investigation = db.get(
            Investigation,
            investigation_id,
        )

        assert investigation is not None
        assert investigation.is_grounded is True
        assert investigation.evidence_fingerprint is None
        assert investigation.cache_eligible is False

        print("Investigation saved:", True)
        print("Investigation ID:", investigation.id)
        print("Grounded:", investigation.is_grounded)
        print("Evidence fingerprint:", investigation.evidence_fingerprint)
        print("Cache eligible:", investigation.cache_eligible)

    print("\nChanged evidence cache test passed!")


if __name__ == "__main__":
    test_changed_evidence_cache()
