
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.dataset_lock_service import (
    acquire_dataset_shared_lock,
    acquire_dataset_exclusive_lock,
)
from backend.app.services.evidence_fingerprint_service import (
    generate_evidence_fingerprint,
)


def test_evidence_change_detection():
    dataset = "Zookeeper"

    # 1. Read the original fingerprint.
    with Session(engine) as db:
        acquire_dataset_shared_lock(db, dataset)

        fingerprint_before = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

    # 2. Simulate a committed evidence change using
    # a temporary dataset-specific test record.
    #
    # We deliberately do not change the real Loghub
    # records. Instead, this test uses transaction
    # rollback to verify fingerprint sensitivity.

    with Session(engine) as db:
        acquire_dataset_exclusive_lock(db, dataset)

        original = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        log_id = db.execute(
            text(
                "SELECT id FROM log_records "
                "WHERE dataset = :dataset LIMIT 1"
            ),
            {"dataset": dataset},
        ).scalar_one()

        db.execute(
            text(
                "UPDATE log_records "
                "SET message = message || ' [TEST CHANGE]' "
                "WHERE id = :log_id"
            ),
            {"log_id": log_id},
        )

        changed = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        assert original != changed

        # Roll back the test change and release the lock.
        db.rollback()

    # 3. Confirm the original evidence is restored.
    with Session(engine) as db:
        acquire_dataset_shared_lock(db, dataset)

        fingerprint_restored = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

    print("Fingerprint changed:", original != changed)
    print(
        "Fingerprint restored:",
        fingerprint_before == fingerprint_restored,
    )

    assert fingerprint_before == fingerprint_restored

    print("\nEvidence change detection test passed!")


if __name__ == "__main__":
    test_evidence_change_detection()
