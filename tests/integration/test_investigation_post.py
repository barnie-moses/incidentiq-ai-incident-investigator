
import os
from unittest.mock import patch

from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.db.models import Investigation


API_MODULE = "backend.app.api.v1.investigations"
SERVICE_MODULE = "backend.app.services.investigation_service"


def test_post_investigation():
    load_dotenv(".env.test")

    database_url = os.environ["TEST_DATABASE_URL"]

    if make_url(database_url).database != "incidentiq_test":
        raise RuntimeError("Tests must use incidentiq_test.")

    test_engine = create_engine(database_url)

    question = "Why did the integration test server fail?"
    dataset = "Zookeeper"

    mock_result = {
        "question": question,
        "dataset": dataset,
        "final_report": "The test server lost connectivity.",
        "grounding_verdict": "grounded",
        "is_grounded": True,
        "verification_reason": "Supported by test evidence.",
        "revision_count": 0,
        "relevant_logs": [
            {"log_id": 1, "message": "Connection timeout"}
        ],
        "context_logs": [],
        "unsupported_claims": [],
        "missing_evidence": [],
    }

    investigation_id = None

    try:
        with (
            patch(f"{SERVICE_MODULE}.engine", test_engine),
            patch(
                f"{SERVICE_MODULE}.embed_question",
                return_value=[0.0] * 384,
            ),
            patch(
                f"{SERVICE_MODULE}.find_similar_investigations",
                return_value=[],
            ),
            patch(
                f"{SERVICE_MODULE}.graph.invoke",
                return_value=mock_result.copy(),
            ) as mock_graph,
            patch(
                f"{SERVICE_MODULE}.save_question_embedding"
            ),
            patch(
                f"{API_MODULE}.get_available_datasets",
                return_value=["Zookeeper"],
            ),
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/api/v1/investigations",
                    json={
                        "question": question,
                        "dataset": dataset,
                    },
                )

        assert response.status_code == 200, response.text

        data = response.json()
        investigation_id = data["investigation_id"]

        assert investigation_id is not None
        assert data["question"] == question
        assert data["dataset"] == dataset
        assert data["final_report"] == mock_result["final_report"]
        assert data["is_grounded"] is True
        assert data["cache_hit"] is False
        assert data["cache_type"] == "miss"

        mock_graph.assert_called_once()

        # Verify persistence using a new database session.
        with Session(test_engine) as db:
            saved = db.get(Investigation, investigation_id)

            assert saved is not None
            assert saved.final_report == mock_result["final_report"]
            assert saved.is_grounded is True

        print("POST investigation integration test passed!")

    finally:
        if investigation_id is not None:
            with Session(test_engine) as db:
                saved = db.get(Investigation, investigation_id)

                if saved is not None:
                    db.delete(saved)
                    db.commit()

        test_engine.dispose()


if __name__ == "__main__":
    test_post_investigation()
