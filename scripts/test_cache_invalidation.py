from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.evidence_fingerprint_service import (
    generate_evidence_fingerprint,
)
from backend.app.services.investigation_history_service import (
    find_cached_investigation,
)


def main():
    question = "What caused a connection timeout?"
    dataset = "Zookeeper"

    with Session(engine) as db:
        fingerprint = generate_evidence_fingerprint(
            db=db,
            dataset=dataset
        )

        # Check the current evidence
        cached = find_cached_investigation(
            db=db,
            question=question,
            dataset=dataset,
            evidence_fingerprint=fingerprint
        )

        print("Original fingerprint:", fingerprint)
        print("Original cache hit:", cached is not None)

        # Simulate changed evidence
        modified_fingerprint = "0" * 64

        cached_after_change = find_cached_investigation(
            db=db,
            question=question,
            dataset=dataset,
            evidence_fingerprint=modified_fingerprint
        )

        print(
            "Cache hit after evidence change:",
            cached_after_change is not None
        )

        assert cached is not None
        assert cached_after_change is None

        print("Cache invalidation test passed!")


if __name__ == "__main__":
    main()