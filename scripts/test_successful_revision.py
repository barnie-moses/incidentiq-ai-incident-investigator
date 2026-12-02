
from unittest.mock import patch

from backend.app.agents.graph import build_graph


def main():
    calls = {"verify": 0}

    def fake_retrieve(state):
        return {
            "relevant_logs": [
                {"log_id": 1, "message": "Connection timeout"}
            ]
        }

    def fake_investigate(state):
        return {
            "investigation": "The network caused the timeout."
        }

    def fake_verify(state):
        calls["verify"] += 1

        if calls["verify"] == 1:
            return {
                "is_grounded": False,
                "grounding_verdict": "not_grounded",
                "verification_reason": "Network failure is not proven.",
                "unsupported_claims": [
                    "The network caused the timeout."
                ],
                "missing_evidence": ["Network metrics"]
            }

        return {
            "is_grounded": True,
            "grounding_verdict": "grounded",
            "verification_reason": "The revised investigation is supported.",
            "unsupported_claims": [],
            "missing_evidence": []
        }

    def fake_revise(state):
        return {
            "investigation": (
                "A connection timeout occurred, "
                "but the root cause is unknown."
            ),
            "revision_count": state.revision_count + 1
        }

    with (
        patch("backend.app.agents.graph.retrieve_evidence", fake_retrieve),
        patch("backend.app.agents.graph.investigate_incident", fake_investigate),
        patch("backend.app.agents.graph.verify_grounding", fake_verify),
        patch("backend.app.agents.graph.revise_investigation", fake_revise)
    ):
        test_graph = build_graph()

    result = test_graph.invoke({
        "question": "What caused the timeout?",
        "dataset": "Zookeeper"
    })

    assert calls["verify"] == 2
    assert result["revision_count"] == 1
    assert result["grounding_verdict"] == "grounded"
    assert result["final_report"] == (
        "A connection timeout occurred, "
        "but the root cause is unknown."
    )

    print("Verification attempts:", calls["verify"])
    print("Revision count:", result["revision_count"])
    print("Grounding verdict:", result["grounding_verdict"])
    print("Final report:", result["final_report"])
    print("\nSuccessful revision test passed!")


if __name__ == "__main__":
    main()
