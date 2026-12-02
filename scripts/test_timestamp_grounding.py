
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from backend.app.agents.state import IncidentState
from backend.app.agents.nodes import verify_grounding
from backend.app.graders.deterministic_grounding import (
    verify_log_timestamps
)


# --------------------------------------------------
# Shared test data
# --------------------------------------------------

def get_test_logs():
    return [
        {
            "log_id": 31275,
            "timestamp": datetime(
                2015, 7, 29, 21, 34, 48, 1000,
                tzinfo=timezone.utc
            ),
            "component": "ZooKeeperServer",
            "message": "Expiring session, timeout exceeded"
        }
    ]


def get_investigation(timestamp: str) -> str:
    """
    Create a complete investigation with an
    Incident Timeline section.
    """

    return (
        "### 1. Confirmed Observations\n"
        "The ZooKeeper server expired a session "
        "(Log ID 31275).\n\n"

        "### 2. Incident Timeline\n"
        f"- **Log ID 31275** at `{timestamp}`\n"
        "  - **Component:** ZooKeeperServer\n"
        "  - **Event:** Expiring session, timeout exceeded\n\n"

        "### 3. Root Cause Status\n"
        "The underlying cause is unknown."
    )


# --------------------------------------------------
# Test 1: Incorrect timestamp integration
# --------------------------------------------------

def test_incorrect_timestamp():

    state = IncidentState(
        question="What caused the session timeout?",
        investigation=get_investigation(
            "2015-07-30 21:34:48.001 UTC"
        ),
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    # Gemini must not run when the timestamp is incorrect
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

    assert "2015-07-29" in result["missing_evidence"][0]

    print("\nIncorrect timestamp integration test passed!")


# --------------------------------------------------
# Test 2: Correct timestamp integration
# --------------------------------------------------

def test_correct_timestamp():

    state = IncidentState(
        question="What caused the session timeout?",
        investigation=get_investigation(
            "2015-07-29 21:34:48.001 UTC"
        ),
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    # Simulate a successful Gemini grounding response
    mock_grade = SimpleNamespace(
        verdict="grounded",
        reason="The investigation is supported by the logs.",
        unsupported_claims=[],
        missing_evidence=[]
    )

    with patch(
        "backend.app.agents.nodes.grade_grounding",
        return_value=mock_grade
    ) as mock_grader:

        result = verify_grounding(state)

        mock_grader.assert_called_once()

    print("Verdict:", result["grounding_verdict"])
    print("Reason:", result["verification_reason"])

    assert result["is_grounded"] is True
    assert result["grounding_verdict"] == "grounded"

    print("\nCorrect timestamp integration test passed!")


# --------------------------------------------------
# Test 3: Correct Markdown timestamp
# --------------------------------------------------

def test_correct_markdown_timestamp():

    investigation = (
        "- **Log ID 31275** at 2015-07-29 21:34:48.001 UTC\n"
        "  Component: ZooKeeperServer\n"
        "  Event: Expiring session, timeout exceeded"
    )

    result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Correct Markdown timestamp:", result)

    assert result["valid"] is True
    assert "31275" in result["verified_ids"]
    assert result["mismatches"] == []

    print("Correct Markdown timestamp test passed!")


# --------------------------------------------------
# Test 4: Incorrect Markdown timestamp
# --------------------------------------------------

def test_incorrect_markdown_timestamp():

    investigation = (
        "- **Log ID 31275** at 2015-07-30 21:34:48.001 UTC\n"
        "  Component: ZooKeeperServer\n"
        "  Event: Expiring session, timeout exceeded"
    )

    result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Incorrect Markdown timestamp:", result)

    assert result["valid"] is False
    assert len(result["mismatches"]) == 1
    assert result["mismatches"][0]["log_id"] == "31275"

    print("Incorrect Markdown timestamp test passed!")


# --------------------------------------------------
# Test 5: Correct timestamp enclosed in backticks
# --------------------------------------------------

def test_correct_backtick_timestamp():

    investigation = (
        "- **Log ID 31275** at `2015-07-29 21:34:48.001 UTC`\n"
        "  - **Component:** ZooKeeperServer\n"
        "  - **Event:** Expiring session, timeout exceeded"
    )

    result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Correct backtick timestamp:", result)

    assert result["valid"] is True
    assert "31275" in result["verified_ids"]
    assert result["mismatches"] == []

    print("Correct backtick timestamp test passed!")


# --------------------------------------------------
# Test 6: Incorrect timestamp enclosed in backticks
# --------------------------------------------------

def test_incorrect_backtick_timestamp():

    investigation = (
        "- **Log ID 31275** at `2015-07-30 21:34:48.001 UTC`\n"
        "  - **Component:** ZooKeeperServer\n"
        "  - **Event:** Expiring session, timeout exceeded"
    )

    result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Incorrect backtick timestamp:", result)

    assert result["valid"] is False
    assert len(result["mismatches"]) == 1
    assert result["mismatches"][0]["log_id"] == "31275"

    print("Incorrect backtick timestamp test passed!")


# --------------------------------------------------
# Test 7: Correct parenthesized timestamp
# --------------------------------------------------

def test_parenthesized_timestamp():

    investigation = (
        "### 2. Incident Timeline\n"
        "- **Log ID 31275** (2015-07-29 21:34:48.001 UTC)\n"
        "  - **Component:** ZooKeeperServer\n"
        "  - **Event:** Expiring session, timeout exceeded"
    )

    result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Parenthesized timestamp:", result)

    assert result["valid"] is True
    assert result["verified_ids"] == ["31275"]
    assert result["mismatches"] == []

    print("Parenthesized timestamp test passed!")


# --------------------------------------------------
# Run all tests
# --------------------------------------------------

if __name__ == "__main__":

    test_incorrect_timestamp()

    test_correct_timestamp()

    test_correct_markdown_timestamp()

    test_incorrect_markdown_timestamp()

    test_correct_backtick_timestamp()

    test_incorrect_backtick_timestamp()

    test_parenthesized_timestamp()

    print("\nAll timestamp grounding tests passed!")
