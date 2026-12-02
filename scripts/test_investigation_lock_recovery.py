
import threading
from uuid import uuid4

from sqlalchemy import text

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.database import engine
from backend.app.services.investigation_lock_service import (
    investigation_lock,
    InvestigationLockTimeoutError,
)


def test_investigation_lock_recovery():
    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the service fail?"
    fingerprint = "recovery_test_fingerprint"

    first_acquired = threading.Event()
    release_first = threading.Event()
    results = {}
    errors = []

    def request_a():
        try:
            with investigation_lock(
                engine=engine,
                dataset=dataset,
                question=question,
                evidence_fingerprint=fingerprint,
                cache_version=CACHE_VERSION,
            ):
                first_acquired.set()

                if not release_first.wait(timeout=10):
                    raise TimeoutError(
                        "Timed out waiting to release Request A"
                    )

        except Exception as error:
            errors.append(error)
            first_acquired.set()

    thread_a = threading.Thread(target=request_a)
    thread_a.start()

    try:
        assert first_acquired.wait(timeout=10)

        # Request B should time out while A holds the lock.
        try:
            with investigation_lock(
                engine=engine,
                dataset=dataset,
                question=question,
                evidence_fingerprint=fingerprint,
                cache_version=CACHE_VERSION,
                timeout_seconds=0.5,
            ):
                results["b_acquired"] = True

        except InvestigationLockTimeoutError:
            results["b_timed_out"] = True

        assert results.get("b_timed_out") is True
        assert results.get("b_acquired") is not True

    finally:
        # Always release A, even if B fails unexpectedly.
        release_first.set()
        thread_a.join(timeout=15)

    assert not thread_a.is_alive()
    assert not errors, f"Request A errors: {errors}"

    # Request C should now acquire the same lock.
    with investigation_lock(
        engine=engine,
        dataset=dataset,
        question=question,
        evidence_fingerprint=fingerprint,
        cache_version=CACHE_VERSION,
        timeout_seconds=2,
    ):
        results["c_acquired"] = True

    assert results["c_acquired"] is True

    # Check that a database connection remains usable.
    with engine.connect() as connection:
        database_responded = (
            connection.execute(text("SELECT 1")).scalar_one()
            == 1
        )

    assert database_responded

    print("Request B timed out:", True)
    print("Request C acquired lock:", True)
    print("Database connection usable:", True)
    print("\nInvestigation lock recovery test passed!")


if __name__ == "__main__":
    test_investigation_lock_recovery()
