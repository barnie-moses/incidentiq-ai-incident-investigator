
from datetime import datetime, timezone
from unittest.mock import patch

from backend.app.agents.state import IncidentState
from backend.app.agents.nodes import verify_grounding


def test_incorrect_component():

    state = IncidentState(
        question="What caused the session timeout?",
        investigation=(
            "Log ID 31275 at 2015-07-29 21:34:48.001 UTC\n"
            "Component: HadoopNameNode\n"
            "Event: Session expired."
        ),
        relevant_logs=[
            {
                "log_id": 31275,
                "timestamp": datetime(
                    2015, 7, 29, 21, 34, 48, 1000,
                    tzinfo=timezone.utc
                ),
                "component": "ZooKeeperServer",
                "message": "Expiring session, timeout exceeded"
            }
        ],
        context_logs=[]
    )

    # Gemini should not run when component validation fails
    with patch(
        "backend.app.agents.nodes.grade_grounding"
    ) as mock_grader:

        result = verify_grounding(state)
        mock_grader.assert_not_called()

    print("Verdict:", result["grounding_verdict"])
    print("Reason:", result["verification_reason"])
    print("Unsupported:", result["unsupported_claims"])

    assert result["is_grounded"] is False
    assert result["grounding_verdict"] == "not_grounded"

    assert "ZooKeeperServer" in (
        result["missing_evidence"][0]
    )

    print("\nComponent grounding test passed!")


def test_correct_component():

    state = IncidentState(
        question="What caused the session timeout?",
        investigation=(
            "Log ID 31275 at 2015-07-29 21:34:48.001 UTC\n"
            "Component: ZooKeeperServer\n"
            "Event: Session expired."
        ),
        relevant_logs=[
            {
                "log_id": 31275,
                "timestamp": datetime(
                    2015, 7, 29, 21, 34, 48, 1000,
                    tzinfo=timezone.utc
                ),
                "component": "ZooKeeperServer",
                "message": "Expiring session, timeout exceeded"
            }
        ],
        context_logs=[]
    )

    with patch(
        "backend.app.agents.nodes.grade_grounding"
    ) as mock_grader:

        mock_grader.return_value.verdict = "grounded"
        mock_grader.return_value.reason = (
            "The investigation matches the log evidence."
        )
        mock_grader.return_value.unsupported_claims = []
        mock_grader.return_value.missing_evidence = []

        result = verify_grounding(state)

        mock_grader.assert_called_once()

    print("Correct component verdict:", result["grounding_verdict"])

    assert result["is_grounded"] is True
    assert result["grounding_verdict"] == "grounded"

    print("Correct component grounding test passed!")



if __name__ == "__main__":
    test_incorrect_component()
    test_correct_component()
