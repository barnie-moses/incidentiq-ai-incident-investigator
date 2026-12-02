
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.dataset_lock_service import (
    _dataset_lock_key,
    acquire_dataset_shared_lock,
    acquire_dataset_exclusive_lock,
)


def try_exclusive_lock(session: Session, dataset: str) -> bool:
    key = _dataset_lock_key(dataset)

    return bool(
        session.execute(
            text("SELECT pg_try_advisory_xact_lock(:key)"),
            {"key": key}
        ).scalar_one()
    )


def try_shared_lock(session: Session, dataset: str) -> bool:
    key = _dataset_lock_key(dataset)

    return bool(
        session.execute(
            text("SELECT pg_try_advisory_xact_lock_shared(:key)"),
            {"key": key}
        ).scalar_one()
    )


def main():
    dataset = "Zookeeper"

    with Session(engine) as session_a, Session(engine) as session_b:
        try:
            # Session A acquires a shared lock.
            acquire_dataset_shared_lock(session_a, dataset)

            # Another shared lock should succeed.
            shared_allowed = try_shared_lock(
                session_b, dataset
            )

            print("Two shared locks allowed:", shared_allowed)
            assert shared_allowed

            # Release Session B's shared lock.
            session_b.rollback()

            # Exclusive lock should fail while A holds shared.
            exclusive_allowed = try_exclusive_lock(
                session_b, dataset
            )

            print(
                "Exclusive lock blocked by shared:",
                not exclusive_allowed
            )
            assert not exclusive_allowed

            # Release Session A's shared lock.
            session_a.rollback()
            session_b.rollback()

            # Session A acquires an exclusive lock.
            acquire_dataset_exclusive_lock(session_a, dataset)

            shared_allowed = try_shared_lock(
                session_b, dataset
            )

            print(
                "Shared lock blocked by exclusive:",
                not shared_allowed
            )
            assert not shared_allowed

            # Different datasets should not block each other.
            other_dataset_allowed = try_shared_lock(
                session_b, "Apache"
            )

            print(
                "Different dataset remains available:",
                other_dataset_allowed
            )
            assert other_dataset_allowed

            print("\nAll dataset lock tests passed.")

        finally:
            session_a.rollback()
            session_b.rollback()


if __name__ == "__main__":
    main()
