
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_create_investigation():
    mock_result = {
        "investigation_id": 100,
        "question": "Why did the service fail?",
        "dataset": "Zookeeper",
        "final_report": "The service failed due to connection errors.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by log evidence.",
        "revision_count": 0,
        "relevant_log_count": 5,
        "context_log_count": 10,
        "unsupported_claims": [],
        "missing_evidence": [],
        "cache_hit": True,
        "cache_type": "exact",
    }

    with patch(
        "backend.app.api.v1.investigations.run_investigation",
        return_value=mock_result,
    ) as mock_run:

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "Why did the service fail?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["investigation_id"] == 100
    assert data["cache_hit"] is True
    assert data["cache_type"] == "exact"
    assert data["relevant_log_count"] == 5
    assert data["context_log_count"] == 10

    mock_run.assert_called_once_with(
        question="Why did the service fail?",
        dataset="Zookeeper",
    )

    print("POST investigation status:", response.status_code)
    print("Cache hit:", data["cache_hit"])
    print("Cache type:", data["cache_type"])
    print("Relevant log count:", data["relevant_log_count"])
    print("Context log count:", data["context_log_count"])
    print("\nInvestigation API test passed!")



from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from backend.app.main import app
from backend.app.services.investigation_lock_service import (
    InvestigationLockTimeoutError,
)


def test_investigation_lock_timeout_api():
    with patch(
        "backend.app.api.v1.investigations.run_investigation",
        side_effect=InvestigationLockTimeoutError(
            "Investigation lock timeout"
        ),
    ):
        response = TestClient(app).post(
            "/api/v1/investigations",
            json={
                "question": "Why did the service fail?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    assert "investigation is currently busy" in (
        response.json()["detail"]
    )

    print("Investigation lock timeout API test passed!")


def test_database_pool_timeout_api():
    with patch(
        "backend.app.api.v1.investigations.run_investigation",
        side_effect=SQLAlchemyTimeoutError(
            "Connection pool exhausted"
        ),
    ):
        response = TestClient(app).post(
            "/api/v1/investigations",
            json={
                "question": "Why did the service fail?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"
    assert "database is temporarily busy" in (
        response.json()["detail"]
    )

    print("Database pool timeout API test passed!")


if __name__ == "__main__":
    test_create_investigation()
    test_investigation_lock_timeout_api()
    test_database_pool_timeout_api()

    print("\nAll investigation API tests passed!")