from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import (
    OperationalError,
    TimeoutError as SQLAlchemyTimeoutError,
)

from backend.app.main import app
from backend.app.services.investigation_lock_service import (
    InvestigationLockTimeoutError,
)


client = TestClient(app)

INVESTIGATIONS_MODULE = "backend.app.api.v1.investigations"
DATASETS_MODULE = "backend.app.api.v1.datasets"

MOCK_DATASETS = [
    "Android",
    "Apache",
    "BGL",
    "Zookeeper",
]


def test_health():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    print("Health endpoint test passed!")


def test_create_investigation():

    mock_result = {
        "question": "What caused a connection timeout?",
        "dataset": "Zookeeper",
        "final_report": "The root cause is unknown.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by logs.",
        "revision_count": 0,
        "relevant_logs": [
            {"log_id": 31275, "message": "Session expired"}
        ],
        "context_logs": [],
        "unsupported_claims": [],
        "missing_evidence": [],
    }

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            return_value=MOCK_DATASETS,
        ) as mock_datasets,
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
            return_value=mock_result,
        ) as mock_service,
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "What caused a connection timeout?",
                "dataset": "Zookeeper",
            },
        )

    mock_datasets.assert_called_once_with()

    mock_service.assert_called_once_with(
        question="What caused a connection timeout?",
        dataset="Zookeeper",
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["grounding_verdict"] == "grounded"
    assert data["is_grounded"] is True
    assert data["relevant_log_count"] == 1
    assert data["context_log_count"] == 0
    assert data["final_report"] == "The root cause is unknown."

    print("Investigation endpoint test passed!")


def test_invalid_request():

    response = client.post(
        "/api/v1/investigations",
        json={
            "question": "Hi",
            "dataset": "Zookeeper",
        },
    )

    assert response.status_code == 422

    print("Invalid request validation test passed!")


def test_list_datasets():

    with patch(
        f"{DATASETS_MODULE}.get_available_datasets",
        return_value=MOCK_DATASETS,
    ) as mock_service:

        response = client.get("/api/v1/datasets")

    mock_service.assert_called_once_with()

    assert response.status_code == 200

    assert response.json() == {
        "datasets": MOCK_DATASETS
    }

    print("Dataset endpoint test passed!")


def test_get_investigation():

    mock_investigation = SimpleNamespace(
        id=2,
        question="What caused the connection timeout?",
        dataset="Zookeeper",
        final_report="The connection timed out.",
        grounding_verdict="grounded",
        is_grounded=True,
        verification_reason="Supported by log evidence.",
        revision_count=0,
        relevant_log_count=5,
        context_log_count=10,
        unsupported_claims=[],
        missing_evidence=[],
    )

    mock_session = MagicMock()

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.Session",
            return_value=mock_session,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.get_investigation_by_id",
            return_value=mock_investigation,
        ) as mock_service,
    ):

        response = client.get("/api/v1/investigations/2")

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["investigation_id"] == 2
    assert data["dataset"] == "Zookeeper"
    assert data["grounding_verdict"] == "grounded"
    assert data["is_grounded"] is True
    assert data["relevant_log_count"] == 5
    assert data["context_log_count"] == 10
    assert data["final_report"] == "The connection timed out."

    mock_service.assert_called_once()

    assert (
        mock_service.call_args.kwargs["investigation_id"]
        == 2
    )

    print("Investigation retrieval test passed!")


def test_get_missing_investigation():

    mock_session = MagicMock()

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.Session",
            return_value=mock_session,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.get_investigation_by_id",
            return_value=None,
        ) as mock_service,
    ):

        response = client.get(
            "/api/v1/investigations/999999"
        )

    assert response.status_code == 404

    assert (
        response.json()["error"]["message"]
        == "Investigation not found"
    )

    mock_service.assert_called_once()

    print("Missing investigation test passed!")


def test_investigation_lock_timeout_api():

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            return_value=MOCK_DATASETS,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
            side_effect=InvestigationLockTimeoutError(
                "Investigation lock timeout"
            ),
        ),
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "Why did the service fail?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"

    assert "investigation is currently busy" in(
        response.json()["error"]["message"]
    )

    print("Investigation lock timeout API test passed!")


def test_database_pool_timeout_api():

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            return_value=MOCK_DATASETS,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
            side_effect=SQLAlchemyTimeoutError(
                "Connection pool exhausted"
            ),
        ),
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "Why did the service fail?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"

    assert "database is temporarily busy" in (
        response.json()["error"]["message"]
    )

    print("Database pool timeout API test passed!")


def test_investigation_with_unknown_grounding():

    mock_result = {
        "question": "What authentication failures occurred?",
        "dataset": "Zookeeper",
        "final_report": None,
        "grounding_verdict": None,
        "is_grounded": None,
        "verification_reason": None,
        "revision_count": 0,
        "relevant_log_count": 0,
        "context_log_count": 0,
        "unsupported_claims": [],
        "missing_evidence": [],
        "cache_hit": False,
        "cache_type": "miss",
    }

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            return_value=MOCK_DATASETS,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
            return_value=mock_result,
        ),
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "What authentication failures occurred?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 200, response.text
    assert response.json()["is_grounded"] is False

    print("Unknown grounding response test passed!")


def test_unexpected_server_error():

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as error_client:

        with (
            patch(
                f"{INVESTIGATIONS_MODULE}.get_available_datasets",
                return_value=MOCK_DATASETS,
            ),
            patch(
                f"{INVESTIGATIONS_MODULE}.run_investigation",
                side_effect=RuntimeError(
                    "SECRET_INTERNAL_DATABASE_ERROR"
                ),
            ),
        ):

            response = error_client.post(
                "/api/v1/investigations",
                json={
                    "question": "What caused the Zookeeper failures?",
                    "dataset": "Zookeeper",
                },
            )

    assert response.status_code == 500

    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred.",
            "details": None,
        }
    }

    assert "SECRET_INTERNAL_DATABASE_ERROR" not in response.text

    print("Unexpected server error test passed!")


def test_invalid_dataset():

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            return_value=MOCK_DATASETS,
        ) as mock_datasets,
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
        ) as mock_service,
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "What caused the server failures?",
                "dataset": "FakeDataset",
            },
        )

    assert response.status_code == 422, response.text

    error = response.json()["error"]

    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Invalid dataset."
    assert error["details"]["dataset"] == "FakeDataset"
    assert error["details"]["available_datasets"] == MOCK_DATASETS

    mock_datasets.assert_called_once_with()
    mock_service.assert_not_called()

    print("Invalid dataset test passed!")


def test_dataset_validation_pool_timeout():

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            side_effect=SQLAlchemyTimeoutError(
                "Connection pool exhausted"
            ),
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
        ) as mock_service,
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "What caused the server failures?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"

    assert "database is temporarily busy" in (
        response.json()["error"]["message"]
    )

    mock_service.assert_not_called()

    print("Dataset validation pool timeout testpassed!")


def test_dataset_validation_operational_error():

    database_error = OperationalError(
        "SELECT DISTINCT dataset FROM log_records",
        {},
        Exception("Database unavailable"),
    )

    with (
        patch(
            f"{INVESTIGATIONS_MODULE}.get_available_datasets",
            side_effect=database_error,
        ),
        patch(
            f"{INVESTIGATIONS_MODULE}.run_investigation",
        ) as mock_service,
    ):

        response = client.post(
            "/api/v1/investigations",
            json={
                "question": "What caused the server failures?",
                "dataset": "Zookeeper",
            },
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "5"

    assert response.json()["error"]["message"] == (
        "The database is temporarily unavailable."
    )

    mock_service.assert_not_called()

    print("Dataset validation operational errortest passed!")


if __name__ == "__main__":

    test_health()
    test_create_investigation()
    test_invalid_request()
    test_list_datasets()
    test_get_investigation()
    test_get_missing_investigation()
    test_investigation_lock_timeout_api()
    test_database_pool_timeout_api()
    test_investigation_with_unknown_grounding()
    test_unexpected_server_error()
    test_invalid_dataset()
    test_dataset_validation_pool_timeout()
    test_dataset_validation_operational_error()

    print("\nAll 13 FastAPI tests passed!")
