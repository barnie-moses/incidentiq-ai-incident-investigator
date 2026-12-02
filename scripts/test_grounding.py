
from backend.app.agents.graph import graph
from backend.app.agents.state import IncidentState
from backend.app.graders.grounding import grade_grounding


def main():
    initial_state = IncidentState(
        question="What caused a connection timeout?",
        dataset="Zookeeper"
    )

    # Run retrieval and investigation
    result = graph.invoke(initial_state.model_dump())

    # Verify the investigation
    grade = grade_grounding(
        question=result["question"],
        investigation=result["investigation"],
        relevant_logs=result["relevant_logs"],
        context_logs=result["context_logs"]
    )

    print("\nGROUNDING VERIFICATION")
    print("-" * 50)

    print(f"Verdict: {grade.verdict}")
    print(f"Reason: {grade.reason}")

    print("\nUNSUPPORTED CLAIMS")
    for claim in grade.unsupported_claims:
        print(f"- {claim}")

    print("\nMISSING EVIDENCE")
    for evidence in grade.missing_evidence:
        print(f"- {evidence}")


if __name__ == "__main__":
    main()
