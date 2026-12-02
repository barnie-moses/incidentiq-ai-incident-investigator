
import multiprocessing as mp
import time
from uuid import uuid4

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.services.investigation_lock_service import (
    investigation_lock,
)


def worker_a(dataset, question, fingerprint, ready, results):
    from backend.app.db.database import engine

    with investigation_lock(
        engine=engine,
        dataset=dataset,
        question=question,
        evidence_fingerprint=fingerprint,
        cache_version=CACHE_VERSION,
    ):
        results["a_acquired"] = True
        ready.set()

        # Hold the lock for 2 seconds.
        time.sleep(2)

        # This is recorded while A still holds the lock.
        results["a_finished_protected_work"] = time.monotonic()


def worker_b(dataset, question, fingerprint, ready, results):
    from backend.app.db.database import engine

    if not ready.wait(timeout=10):
        raise TimeoutError("Process A did not acquire the lock")

    start = time.monotonic()

    with investigation_lock(
        engine=engine,
        dataset=dataset,
        question=question,
        evidence_fingerprint=fingerprint,
        cache_version=CACHE_VERSION,
    ):
        results["b_acquired"] = time.monotonic()
        results["b_wait"] = results["b_acquired"] - start


def test_multiprocess_lock():
    ctx = mp.get_context("spawn")

    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the service fail?"
    fingerprint = "multiprocess_test_fingerprint"

    with ctx.Manager() as manager:
        ready = ctx.Event()
        results = manager.dict()

        process_a = ctx.Process(
            target=worker_a,
            args=(dataset, question, fingerprint, ready, results),
        )

        process_b = ctx.Process(
            target=worker_b,
            args=(dataset, question, fingerprint, ready, results),
        )

        process_a.start()
        process_b.start()

        process_a.join(timeout=30)
        process_b.join(timeout=30)

        if process_a.is_alive() or process_b.is_alive():
            process_a.terminate()
            process_b.terminate()
            process_a.join()
            process_b.join()
            raise TimeoutError("A process did not finish")

        assert process_a.exitcode == 0, (
            f"Process A failed: {process_a.exitcode}"
        )
        assert process_b.exitcode == 0, (
            f"Process B failed: {process_b.exitcode}"
        )

        assert results["a_acquired"] is True

        # B must enter after A finishes its protected work.
        assert (
            results["b_acquired"]
            >= results["a_finished_protected_work"]
        ), "Process B entered while A still held the lock"

        print(
            "Process B waited (seconds):",
            round(results["b_wait"], 2),
        )
        print(
            "Process B entered after A's protected work:",
            True,
        )
        print("\nMultiprocess investigation lock test passed!")


if __name__ == "__main__":
    test_multiprocess_lock()
