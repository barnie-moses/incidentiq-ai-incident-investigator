
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.database import DATABASE_URL
from backend.app.services.investigation_lock_service import (
    investigation_lock,
)


def test_investigation_pool_pressure():
    # Only one connection is available.
    test_engine = create_engine(
        DATABASE_URL,
        pool_size=1,
        max_overflow=0,
        pool_timeout=1,
        pool_pre_ping=True,
    )

    dataset = f"test_{uuid4().hex[:12]}"
    question = "Why did the service fail?"
    fingerprint = "pool_pressure_test_fingerprint"

    results = {}

    try:
        # Hold the investigation lock using the only
        # connection available in the test pool.
        with investigation_lock(
            engine=test_engine,
            dataset=dataset,
            question=question,
            evidence_fingerprint=fingerprint,
            cache_version=CACHE_VERSION,
        ):
            results["lock_acquired"] = True

            # A second connection cannot be obtained
            # because the pool is exhausted.
            try:
                with test_engine.connect():
                    results["unexpected_connection"] = True

            except SQLAlchemyTimeoutError:
                results["pool_timeout"] = True

        # The investigation lock context has exited.
        # The connection should now be reusable.
        with test_engine.connect() as connection:
            results["connection_recovered"] = (
                connection.execute(text("SELECT 1")).scalar_one()
                == 1
            )

        # Verify the investigation lock can be acquired again.
        with investigation_lock(
            engine=test_engine,
            dataset=dataset,
            question=question,
            evidence_fingerprint=fingerprint,
            cache_version=CACHE_VERSION,
            timeout_seconds=2,
        ):
            results["lock_reacquired"] = True

        assert results.get("lock_acquired") is True
        assert results.get("pool_timeout") is True
        assert results.get("unexpected_connection") is not True
        assert results.get("connection_recovered") is True
        assert results.get("lock_reacquired") is True

        print("Investigation lock acquired:", True)
        print("Pool timeout triggered:", True)
        print("Connection recovered:", True)
        print("Investigation lock reacquired:", True)
        print("\nInvestigation pool pressure test passed!")

    finally:
        test_engine.dispose()


if __name__ == "__main__":
    test_investigation_pool_pressure()
