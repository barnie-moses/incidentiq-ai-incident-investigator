
from backend.app.agents.state import IncidentState
from backend.app.agents.nodes import retrieve_evidence


def main():
    state = IncidentState(
        question="What caused a connection timeout?",
        dataset="Zookeeper"
    )

    results = retrieve_evidence(state)

    print(f"Relevant logs: {len(results['relevant_logs'])}")
    print(f"Uncertain logs: {len(results['uncertain_logs'])}")
    print(f"Rejected logs: {len(results['rejected_logs'])}")
    print(f"Context logs: {len(results['context_logs'])}")

    print("\nRELEVANT LOGS")

    for log in results["relevant_logs"]:
        print(f"{log['log_id']}: {log['message']}")


if __name__ == "__main__":
    main()
