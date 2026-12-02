
import threading
import time

from backend.app.db.database import engine
from backend.app.core.cache_config import CACHE_VERSION
from backend.app.services.investigation_lock_service import (
    investigation_lock,
)


def test_concurrent_investigation_lock():
    dataset = "Zookeeper"
    question = "Why did the connection time out?"
    fingerprint = "test_fingerprint"

    first_acquired = threading.Event()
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
                results["a_acquired"] = time.monotonic()
                first_acquired.set()

                # Simulate LangGraph execution.
                time.sleep(2)

            results["a_released"] = time.monotonic()

        except Exception as error:
            errors.append(error)
            first_acquired.set()

    def request_b():
        try:
            if not first_acquired.wait(timeout=10):
                raise TimeoutError("Request A did not start")

            start = time.monotonic()

            with investigation_lock(
                engine=engine,
                dataset=dataset,
                question=question,
                evidence_fingerprint=fingerprint,
                cache_version=CACHE_VERSION,
            ):
                results["b_acquired"] = time.monotonic()
                results["b_wait"] = (
                    results["b_acquired"] - start
                )

        except Exception as error:
            errors.append(error)

    thread_a = threading.Thread(target=request_a)
    thread_b = threading.Thread(target=request_b)

    thread_a.start()
    thread_b.start()

    thread_a.join(timeout=15)
    thread_b.join(timeout=15)

    assert not thread_a.is_alive(), "Request A did not finish"
    assert not thread_b.is_alive(), "Request B did not finish"
    assert not errors, f"Thread errors: {errors}"

    assert results["b_acquired"] >= results["a_released"]

    print(
        "Request B waited (seconds):",
        round(results["b_wait"], 2),
    )
    print(
        "Request B entered after Request A released:",
        True,
    )
    print("\nConcurrent investigation lock test passed!")


if __name__ == "__main__":
    test_concurrent_investigation_lock()
