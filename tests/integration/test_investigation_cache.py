
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.models import Investigation
from backend.app.services.investigation_history_service import (
    find_cached_investigation,
    save_investigation,
)


def test_exact_cache_hit():
    load_dotenv(".env.test")

    database_url = os.environ["TEST_DATABASE_URL"]
    url = make_url(database_url)

    if url.database != "incidentiq_test":
        raise RuntimeError("Tests must use incidentiq_test.")

    engine = create_engine(database_url)

    result = {
        "question": "Why did the test server fail?",
        "dataset": "Zookeeper",
        "final_report": "The test server lost connectivity.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by test logs.",
        "revision_count": 0,
        "relevant_logs": [{"log_id": i, "dataset": "Zookeeper", "message": f"Fixture log {i}"} for i in [1, 2]],
        "context_logs": [{"log_id": i, "dataset": "Zookeeper", "message": f"Fixture log {i}"} for i in [3, 4]],
    }

    investigation_id = None

    try:
        # Save an investigation.
        with Session(engine) as db:
            saved = save_investigation(
                db=db,
                result=result,
                evidence_fingerprint="cache-test-fingerprint",
            )

            investigation_id = saved.id
            db.commit()

        # Search for the cached investigation.
        with Session(engine) as db:
            cached = find_cached_investigation(
                db=db,
                question="  WHY did the test server fail?  ",
                dataset="Zookeeper",
                evidence_fingerprint="cache-test-fingerprint",
                cache_version=CACHE_VERSION,
            )

            assert cached is not None
            assert cached.id == investigation_id
            assert cached.final_report == result["final_report"]
            assert cached.cache_eligible is True

        print("Exact cache integration test passed!")

    finally:
        # Remove only the record created by this test.
        if investigation_id is not None:
            with Session(engine) as db:
                saved = db.get(Investigation, investigation_id)

                if saved is not None:
                    db.delete(saved)
                    db.commit()

        engine.dispose()



def test_exact_cache_miss():
    load_dotenv(".env.test")

    database_url = os.environ["TEST_DATABASE_URL"]
    url = make_url(database_url)

    if url.database != "incidentiq_test":
        raise RuntimeError("Tests must use incidentiq_test.")

    engine = create_engine(database_url)

    result = {
        "question": "Why did the test server fail?",
        "dataset": "Zookeeper",
        "final_report": "The test server lost connectivity.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
    }

    investigation_id = None

    try:
        with Session(engine) as db:
            saved = save_investigation(
                db=db,
                result=result,
                evidence_fingerprint="cache-miss-test-fingerprint",
            )

            investigation_id = saved.id
            db.commit()

        with Session(engine) as db:
            # Different question
            assert find_cached_investigation(
                db,
                "Why did the database crash?",
                "Zookeeper",
                "cache-miss-test-fingerprint",
            ) is None

            # Different dataset
            assert find_cached_investigation(
                db,
                result["question"],
                "HDFS",
                "cache-miss-test-fingerprint",
            ) is None

            # Different evidence fingerprint
            assert find_cached_investigation(
                db,
                result["question"],
                "Zookeeper",
                "different-fingerprint",
            ) is None

            # Different cache version
            assert find_cached_investigation(
                db,
                result["question"],
                "Zookeeper",
                "cache-miss-test-fingerprint",
                cache_version="test-old-version",
            ) is None

        print("Exact cache miss integration test passed!")

    finally:
        if investigation_id is not None:
            with Session(engine) as db:
                saved = db.get(Investigation, investigation_id)

                if saved is not None:
                    db.delete(saved)
                    db.commit()

        engine.dispose()


def test_ungrounded_investigation_not_cached():
    load_dotenv(".env.test")

    database_url = os.environ["TEST_DATABASE_URL"]
    url = make_url(database_url)

    if url.database != "incidentiq_test":
        raise RuntimeError("Tests must use incidentiq_test.")

    engine = create_engine(database_url)

    result = {
        "question": "Why did the ungrounded test server fail?",
        "dataset": "Zookeeper",
        "final_report": "The server failed for an unknown reason.",
        "grounding_verdict": "not_grounded",
        "is_grounded": False,
        "verification_reason": "Insufficient supporting evidence.",
    }

    investigation_id = None

    try:
        with Session(engine) as db:
            saved = save_investigation(
                db=db,
                result=result,
                evidence_fingerprint="ungrounded-test-fingerprint",
            )

            investigation_id = saved.id

            assert saved.cache_eligible is False

            db.commit()

        with Session(engine) as db:
            cached = find_cached_investigation(
                db=db,
                question=result["question"],
                dataset="Zookeeper",
                evidence_fingerprint="ungrounded-test-fingerprint",
                cache_version=CACHE_VERSION,
            )

            assert cached is None

        print("Ungrounded cache integration test passed!")

    finally:
        if investigation_id is not None:
            with Session(engine) as db:
                saved = db.get(Investigation, investigation_id)

                if saved is not None:
                    db.delete(saved)
                    db.commit()

        engine.dispose()


if __name__ == "__main__":
    test_exact_cache_hit()
    test_exact_cache_miss()
    test_ungrounded_investigation_not_cached()
