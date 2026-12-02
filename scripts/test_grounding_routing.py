
from backend.app.agents.state import IncidentState
from backend.app.agents.routing import route_after_grounding


def main():

    test_cases = [
        ("grounded", 0, "accepted"),
        ("partially_grounded", 0, "revise"),
        ("not_grounded", 0, "revise"),
        ("partially_grounded", 1, "revise"),
        ("not_grounded", 2, "rejected"),
        ("partially_grounded", 2, "rejected")
    ]

    for verdict, revision_count, expected in test_cases:

        state = IncidentState(
            question="What caused a connection timeout?",
            grounding_verdict=verdict,
            revision_count=revision_count
        )

        result = route_after_grounding(state)

        assert result == expected, (
            f"Expected {expected}, got {result}"
        )

        print(
            f"Verdict: {verdict}, "
            f"Revisions: {revision_count}, "
            f"Route: {result}"
        )


if __name__ == "__main__":
    main()
