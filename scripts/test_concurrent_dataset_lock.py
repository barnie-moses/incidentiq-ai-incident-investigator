
import threading
import time

from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.dataset_lock_service import (
    acquire_dataset_shared_lock,
    acquire_dataset_exclusive_lock,
)


def test_concurrent_locks():
    dataset = "Zookeeper"

    shared_acquired = threading.Event()
    exclusive_acquired = threading.Event()

    results = {}

    def investigation():
        with Session(engine) as db:
            acquire_dataset_shared_lock(db, dataset)
            shared_acquired.set()

            # Simulate a short protected cache validation.
            time.sleep(2)

            results["shared_released_at"] = time.monotonic()
            db.commit()

    def ingestion():
        shared_acquired.wait()

        with Session(engine) as db:
            start = time.monotonic()

            # This should wait for the shared lock.
            acquire_dataset_exclusive_lock(db, dataset)

            results["exclusive_wait_seconds"] = (
                time.monotonic() - start
            )
            results["exclusive_acquired_at"] = time.monotonic()

            exclusive_acquired.set()
            db.commit()

    investigation_thread = threading.Thread(
        target=investigation
    )
    ingestion_thread = threading.Thread(
        target=ingestion
    )

    investigation_thread.start()
    ingestion_thread.start()

    investigation_thread.join(timeout=15)
    ingestion_thread.join(timeout=15)

    assert not investigation_thread.is_alive()
    assert not ingestion_thread.is_alive()
    assert exclusive_acquired.is_set()

    print(
        "Exclusive lock waited (seconds):",
        round(results["exclusive_wait_seconds"], 2),
    )

    assert (
        results["exclusive_acquired_at"]
        >= results["shared_released_at"]
    )

    print("Exclusive lock acquired after shared lock released: True")
    print("\nConcurrent dataset lock test passed!")


if __name__ == "__main__":
    test_concurrent_locks()
