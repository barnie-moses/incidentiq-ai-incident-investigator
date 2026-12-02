
from datetime import datetime, timezone

from backend.app.graders.deterministic_grounding import (
    verify_log_timestamps,
    verify_log_components,
)


# Six ZooKeeper events
logs = [
    {
        "log_id": 31275,
        "timestamp": datetime(2015, 7, 29, 21, 34, 48, 1000, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
    {
        "log_id": 31277,
        "timestamp": datetime(2015, 7, 29, 21, 36, 24, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
    {
        "log_id": 31278,
        "timestamp": datetime(2015, 7, 29, 21, 36, 26, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
    {
        "log_id": 31329,
        "timestamp": datetime(2015, 7, 30, 16, 21, 28, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
    {
        "log_id": 31330,
        "timestamp": datetime(2015, 7, 30, 16, 21, 28, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
    {
        "log_id": 31331,
        "timestamp": datetime(2015, 7, 30, 16, 49, 18, 1000, tzinfo=timezone.utc),
        "component": "ZooKeeperServer",
    },
]


def build_timeline(logs):
    """
    Build a Markdown timeline from log evidence.
    """
    entries = []

    for log in logs:
        timestamp = log["timestamp"].strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )[:-3]

        entries.append(
            f"- **Log ID {log['log_id']}** at {timestamp} UTC\n"
            f"  Component: {log['component']}\n"
            f"  Event: Session expired."
        )

    return "\n\n".join(entries)


def validate_timeline(investigation):
    timestamp_result = verify_log_timestamps(
        investigation=investigation,
        relevant_logs=logs,
        context_logs=[],
    )

    component_result = verify_log_components(
        investigation=investigation,
        relevant_logs=logs,
        context_logs=[],
    )

    return timestamp_result, component_result


def test_all_correct():
    investigation = build_timeline(logs)

    timestamp_result, component_result = validate_timeline(
        investigation
    )

    expected_ids = {str(log["log_id"]) for log in logs}

    print("Timestamp verified:", timestamp_result["verified_ids"])
    print("Component verified:", component_result["verified_ids"])

    assert timestamp_result["valid"] is True
    assert component_result["valid"] is True

    assert set(timestamp_result["verified_ids"]) == expected_ids
    assert set(component_result["verified_ids"]) == expected_ids

    assert len(timestamp_result["verified_ids"]) == 6
    assert len(component_result["verified_ids"]) == 6

    print("All six events validated successfully!")


def test_incorrect_timestamp():
    investigation = build_timeline(logs)

    # Change one timestamp without changing the actual evidence
    investigation = investigation.replace(
        "2015-07-30 16:49:18.001 UTC",
        "2015-07-31 16:49:18.001 UTC",
    )

    timestamp_result, _ = validate_timeline(investigation)

    print("Timestamp mismatches:", timestamp_result["mismatches"])

    assert timestamp_result["valid"] is False
    assert len(timestamp_result["mismatches"]) == 1
    assert timestamp_result["mismatches"][0]["log_id"] == "31331"

    print("Incorrect timestamp detected!")


def test_incorrect_component():
    investigation = build_timeline(logs)

    # Change one component without changing the actual evidence
    investigation = investigation.replace(
        "Component: ZooKeeperServer",
        "Component: HadoopNameNode",
        1,
    )

    _, component_result = validate_timeline(investigation)

    print("Component mismatches:", component_result["mismatches"])

    assert component_result["valid"] is False
    assert len(component_result["mismatches"]) == 1
    assert component_result["mismatches"][0]["log_id"] == "31275"

    print("Incorrect component detected!")


if __name__ == "__main__":
    test_all_correct()
    test_incorrect_timestamp()
    test_incorrect_component()

    print("\nAll timeline validation tests passed!")
