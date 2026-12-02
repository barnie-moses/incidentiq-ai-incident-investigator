
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import LogRecord
from backend.app.services.evidence_fingerprint_service import (
    generate_evidence_fingerprint,
)


def test_fingerprint():
    dataset = "Zookeeper"

    with Session(engine) as db:
        original = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        log = db.scalar(
            select(LogRecord)
            .where(LogRecord.dataset == dataset)
            .order_by(LogRecord.id)
            .limit(1)
        )

        if log is None:
            print("No Zookeeper logs found.")
            return

        try:
            log.message = (
                (log.message or "")
                + " [TEMPORARY TEST CHANGE]"
            )

            db.flush()

            modified = generate_evidence_fingerprint(
                db=db,
                dataset=dataset,
            )

            print("Original fingerprint:", original)
            print("Modified fingerprint:", modified)
            print("Fingerprint changed:", original != modified)

        finally:
            db.rollback()

        restored = generate_evidence_fingerprint(
            db=db,
            dataset=dataset,
        )

        print("Restored fingerprint:", restored)
        print("Fingerprint restored:", original == restored)


if __name__ == "__main__":
    test_fingerprint()
