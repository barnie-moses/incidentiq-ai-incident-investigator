
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.dataset_lock_service import (
    _dataset_lock_key,
    acquire_dataset_shared_lock,
)


def main():
    dataset = "Zookeeper"
    key = _dataset_lock_key(dataset)

    with Session(engine) as investigation_db, Session(engine) as ingestion_db:
        try:
            # Investigation acquires a shared lock.
            acquire_dataset_shared_lock(
                investigation_db,
                dataset
            )

            # Ingestion tries to acquire an exclusive lock.
            can_ingest = ingestion_db.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"),
                {"key": key}
            ).scalar_one()

            print(
                "Ingestion blocked during investigation:",
                not can_ingest
            )
            assert not can_ingest

            # Investigation finishes and releases its lock.
            investigation_db.commit()

            # Ingestion can now acquire the exclusive lock.
            can_ingest = ingestion_db.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"),
                {"key": key}
            ).scalar_one()

            print(
                "Ingestion allowed after investigation:",
                can_ingest
            )
            assert can_ingest

            print("\nInvestigation-ingestion lock test passed!")

        finally:
            investigation_db.rollback()
            ingestion_db.rollback()


if __name__ == "__main__":
    main()
