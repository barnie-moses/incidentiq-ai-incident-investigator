
from backend.app.agents.graph import graph
from backend.app.agents.state import IncidentState


def main():
    initial_state = IncidentState(
        question="What caused a connection timeout?",
        dataset="Zookeeper"
    )

    result = graph.invoke(initial_state.model_dump())

    print("\nLANGGRAPH RESULTS")
    print("-" * 50)

    print(f"Question: {result['question']}")
    print(f"Dataset: {result['dataset']}")
    print(f"Relevant logs: {len(result['relevant_logs'])}")
    print(f"Uncertain logs: {len(result['uncertain_logs'])}")
    print(f"Rejected logs: {len(result['rejected_logs'])}")
    print(f"Context logs: {len(result['context_logs'])}")

    print("\nRELEVANT LOGS")

    for log in result["relevant_logs"]:
        print(f"{log['log_id']}: {log['message']}")

    print("\nINCIDENT INVESTIGATION")
    print("-" * 50)
    print(result["investigation"])

    print("\nGROUNDING VERIFICATION")
    print("-" * 50)
    print(f"Is grounded: {result['is_grounded']}")
    print(f"Reason: {result['verification_reason']}")


    print("\nROUTING RESULTS")
    print("-" * 50)

    print("Grounding verdict:", result.get("grounding_verdict"))
    print("Revision count:", result.get("revision_count"))
    print("Unsupported claims:", result.get("unsupported_claims"))
    print("Missing evidence:", result.get("missing_evidence"))

    print("\nFINAL REPORT")
    print("-" * 50)
    print(result.get("final_report"))


if __name__ == "__main__":
    main()
