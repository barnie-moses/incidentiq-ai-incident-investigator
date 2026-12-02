
from backend.app.graders.deterministic_grounding import (
    verify_log_components
)


def test_component_validation():
    logs = [
        {
            "log_id": 31275,
            "component": "ZooKeeperServer"
        }
    ]

    correct = verify_log_components(
        investigation=(
            "Log ID 31275 at 2015-07-29 21:34:48.001 UTC\n"
            "Component: ZooKeeperServer\n"
            "Event: Session expired."
        ),
        relevant_logs=logs,
        context_logs=[]
    )

    incorrect = verify_log_components(
        investigation=(
            "Log ID 31275 at 2015-07-29 21:34:48.001 UTC\n"
            "Component: HadoopNameNode\n"
            "Event: Session expired."
        ),
        relevant_logs=logs,
        context_logs=[]
    )

    print("Correct component:", correct)
    print("Incorrect component:", incorrect)

    assert correct["valid"] is True
    assert correct["verified_ids"] == ["31275"]

    assert incorrect["valid"] is False
    assert len(incorrect["mismatches"]) == 1
    assert (
        incorrect["mismatches"][0]["actual_component"]
        == "ZooKeeperServer"
    )

    print("\nComponent validation tests passed!")


def test_markdown_component_validation():

    logs = [
        {
            "log_id": 31275,
            "component": "ZooKeeperServer"
        }
    ]

    investigation = (
        "- **Log ID 31275** at 2015-07-29 21:34:48.001 UTC\n"
        "  Component: ZooKeeperServer\n"
        "  Event: Session expired."
    )

    result = verify_log_components(
        investigation=investigation,
        relevant_logs=logs,
        context_logs=[]
    )

    print("Markdown component result:", result)

    assert result["valid"] is True
    assert result["verified_ids"] == ["31275"]

    print("Markdown component validation passed!")



if __name__ == "__main__":
    test_component_validation()
    test_markdown_component_validation()
