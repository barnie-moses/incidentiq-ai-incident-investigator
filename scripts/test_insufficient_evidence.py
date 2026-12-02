
from unittest.mock import patch

from backend.app.agents.graph import build_graph


def main():

    def fake_retrieve(state):
        return {
            "relevant_logs": [],
            "uncertain_logs": [],
            "rejected_logs": [],
            "context_logs": []
        }

    def unexpected_call(state):
        raise AssertionError(
            "Investigation or grounding should not run."
        )

    with (
        patch("backend.app.agents.graph.retrieve_evidence", fake_retrieve),
        patch("backend.app.agents.graph.investigate_incident", unexpected_call),
        patch("backend.app.agents.graph.verify_grounding", unexpected_call)
    ):
        test_graph = build_graph()

    result = test_graph.invoke({
        "question": "Why did the database crash?",
        "dataset": "Zookeeper"
    })

    assert result["relevant_logs"] == []
    assert result["final_report"] is not None
    assert result["is_grounded"] is None
    assert result["grounding_verdict"] is None
    assert result.get("revision_count", 0) == 0
    assert "Insufficient evidence" in result["final_report"]

    print("Final report:")
    print(result["final_report"])
    print("\nGrounding:", result["is_grounded"])
    print("Revision count:", result.get("revision_count", 0))
    print("\nInsufficient evidence graph test passed!")


if __name__ == "__main__":
    main()
