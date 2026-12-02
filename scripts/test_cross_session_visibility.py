
from sqlalchemy import text

from backend.app.db.database import engine


def test_cross_session_visibility():
    lock_id = 987654321

    with engine.connect() as session_a:
        with engine.connect() as session_b:

            try:
                # Session A starts a transaction.
                session_a.execute(text("SELECT 1"))

                # Check whether the lock is initially available.
                before = session_a.execute(
                    text(
                        "SELECT pg_try_advisory_lock(:lock_id)"
                    ),
                    {"lock_id": lock_id},
                ).scalar_one()

                if not before:
                    raise RuntimeError(
                        "Test advisory lock is already held."
                    )

                # Release the lock from Session A.
                session_a.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": lock_id},
                )

                # Session B acquires the lock.
                acquired = session_b.execute(
                    text(
                        "SELECT pg_try_advisory_lock(:lock_id)"
                    ),
                    {"lock_id": lock_id},
                ).scalar_one()

                if not acquired:
                    raise RuntimeError(
                        "Session B could not acquire the lock."
                    )

                # Session A checks the shared lock again.
                after = session_a.execute(
                    text(
                        "SELECT pg_try_advisory_lock(:lock_id)"
                    ),
                    {"lock_id": lock_id},
                ).scalar_one()

                print("Lock initially available:", before)
                print("Session B acquired lock:", acquired)
                print("Session A sees lock unavailable:", not after)

                if after:
                    session_a.execute(
                        text("SELECT pg_advisory_unlock(:lock_id)"),
                        {"lock_id": lock_id},
                    )

            finally:
                # Advisory locks are connection-scoped.
                session_a.execute(
                    text("SELECT pg_advisory_unlock_all()")
                )
                session_b.execute(
                    text("SELECT pg_advisory_unlock_all()")
                )

                session_a.rollback()
                session_b.rollback()


if __name__ == "__main__":
    test_cross_session_visibility()
