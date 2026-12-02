
from backend.app.graders.deterministic_grounding import (
    verify_log_messages
)


# --------------------------------------------------
# Shared test data
# --------------------------------------------------

def get_test_logs():
    return [
        {
            "log_id": 31275,
            "component": "ZooKeeperServer",
            "message": (
                "Expiring session 0x14ed93111f20020, "
                "timeout of 10000ms exceeded."
            )
        },
        {
            "log_id": 31331,
            "component": "ZooKeeperServer",
            "message": (
                "Expiring session 0x14ed93111f200d2, "
                "timeout of 10000ms exceeded."
            )
        }
    ]


def get_investigation(
    first_message: str,
    second_message: str | None = None
) -> str:
    """
    Create an investigation containing timeline events.
    """

    investigation = (
        "### 1. Confirmed Observations\n"
        "The ZooKeeper server expired client sessions.\n\n"

        "### 2. Incident Timeline\n"
        "- **Log ID 31275** at `2015-07-29 21:34:48.001 UTC`\n"
        "  - **Component:** ZooKeeperServer\n"
        f"  - **Event:** {first_message}\n"
    )

    if second_message is not None:
        investigation += (
            "\n"
            "- **Log ID 31331** at `2015-07-30 16:49:18.001 UTC`\n"
            "  - **Component:** ZooKeeperServer\n"
            f"  - **Event:** {second_message}\n"
        )

    investigation += (
        "\n### 3. Root Cause Status\n"
        "The underlying cause is unknown.\n"
    )

    return investigation


# --------------------------------------------------
# Test 1: Correct message
# --------------------------------------------------

def test_correct_message():

    investigation = get_investigation(
        "Expiring session 0x14ed93111f20020, "
        "timeout of 10000ms exceeded."
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Correct message:", result)

    assert result["valid"] is True
    assert result["verified_ids"] == ["31275"]
    assert result["mismatches"] == []
    assert result["missing_messages"] == []

    print("Correct message test passed!")


# --------------------------------------------------
# Test 2: Incorrect message
# --------------------------------------------------

def test_incorrect_message():

    investigation = get_investigation(
        "The ZooKeeper server crashed."
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Incorrect message:", result)

    assert result["valid"] is False
    assert len(result["mismatches"]) == 1
    assert result["mismatches"][0]["log_id"] == "31275"
    assert "31275" in result["missing_messages"]

    print("Incorrect message test passed!")


# --------------------------------------------------
# Test 3: Missing event message
# --------------------------------------------------

def test_missing_message():

    investigation = (
        "### 2. Incident Timeline\n"
        "- **Log ID 31275** at `2015-07-29 21:34:48.001 UTC`\n"
        "  - **Component:** ZooKeeperServer\n\n"

        "### 3. Root Cause Status\n"
        "The underlying cause is unknown."
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Missing message:", result)

    assert result["valid"] is False
    assert result["verified_ids"] == []
    assert "31275" in result["missing_messages"]

    print("Missing message test passed!")


# --------------------------------------------------
# Test 4: Correct multiple messages
# --------------------------------------------------

def test_multiple_correct_messages():

    investigation = get_investigation(
        first_message=(
            "Expiring session 0x14ed93111f20020, "
            "timeout of 10000ms exceeded."
        ),
        second_message=(
            "Expiring session 0x14ed93111f200d2, "
            "timeout of 10000ms exceeded."
        )
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Multiple correct messages:", result)

    assert result["valid"] is True
    assert set(result["verified_ids"]) == {
        "31275", "31331"
    }
    assert result["mismatches"] == []
    assert result["missing_messages"] == []

    print("Multiple correct messages test passed!")


# --------------------------------------------------
# Test 5: One incorrect message among multiple events
# --------------------------------------------------

def test_multiple_messages_one_incorrect():

    investigation = get_investigation(
        first_message=(
            "Expiring session 0x14ed93111f20020, "
            "timeout of 10000ms exceeded."
        ),
        second_message="The server crashed unexpectedly."
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("One incorrect message:", result)

    assert result["valid"] is False
    assert "31275" in result["verified_ids"]
    assert "31331" in result["missing_messages"]

    assert any(
        mismatch["log_id"] == "31331"
        for mismatch in result["mismatches"]
    )

    print("Multiple messages with one incorrect test passed!")


# --------------------------------------------------
# Test 6: Plain-text timeline formatting
# --------------------------------------------------

def test_plain_text_message():

    investigation = (
        "### 2. Incident Timeline\n"
        "Log ID 31275 at 2015-07-29 21:34:48.001 UTC\n"
        "Component: ZooKeeperServer\n"
        "Event: Expiring session 0x14ed93111f20020, "
        "timeout of 10000ms exceeded.\n\n"

        "### 3. Root Cause Status\n"
        "The underlying cause is unknown."
    )

    result = verify_log_messages(
        investigation=investigation,
        relevant_logs=get_test_logs(),
        context_logs=[]
    )

    print("Plain-text message:", result)

    assert result["valid"] is True
    assert "31275" in result["verified_ids"]

    print("Plain-text message test passed!")


# --------------------------------------------------
# Run all tests
# --------------------------------------------------

if __name__ == "__main__":

    test_correct_message()
    test_incorrect_message()
    test_missing_message()
    test_multiple_correct_messages()
    test_multiple_messages_one_incorrect()
    test_plain_text_message()

    print("\nAll message validation tests passed!")
