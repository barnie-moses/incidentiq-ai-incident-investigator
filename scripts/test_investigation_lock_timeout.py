
import threading
import time
from uuid import uuid4

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.database import engine
from backend.app.services.investigation_lock_service import (
    investigation_lock,
    InvestigationLockTimeoutError,
)


def test_investigation_lock_timeout():
    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the service time out?"
    fingerprint = "timeout_test_fingerprint"

    first_acquired = threading.Event()
    errors = []
    results = {}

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
                time.sleep(3)

        except Exception as error:
            errors.append(error)
            first_acquired.set()

    def request_b():
        try:
            if not first_acquired.wait(timeout=10):
                raise TimeoutError("Request A did not start")

            start = time.monotonic()

            try:
                with investigation_lock(
                    engine=engine,
                    dataset=dataset,
                    question=question,
                    evidence_fingerprint=fingerprint,
                    cache_version=CACHE_VERSION,
                    timeout_seconds=1,
                ):
                    results["unexpected_acquisition"] = True

            except InvestigationLockTimeoutError:
                results["timed_out"] = True
                results["wait_seconds"] = (
                    time.monotonic() - start
                )

        except Exception as error:
            errors.append(error)

    thread_a = threading.Thread(target=request_a)
    thread_b = threading.Thread(target=request_b)

    thread_a.start()
    thread_b.start()

    thread_a.join(timeout=15)
    thread_b.join(timeout=15)

    assert not thread_a.is_alive()
    assert not thread_b.is_alive()
    assert not errors, f"Unexpected errors: {errors}"

    assert results.get("timed_out") is True
    assert results.get("unexpected_acquisition") is not True

    print("Request B timed out:", True)
    print(
        "Request B waited (seconds):",
        round(results["wait_seconds"], 2),
    )
    print("\nInvestigation lock timeout test passed!")


if __name__ == "__main__":
    test_investigation_lock_timeout()
