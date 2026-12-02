
from backend.app.retrieval.incident_retrieval import retrieve_incident_evidence


def main():
    results = retrieve_incident_evidence(
        query="What caused a connection timeout?",
        dataset="Zookeeper",
        top_k=5,
        candidate_k=100,
        context_window=5
    )

    print(f"\nQuestion: {results['question']}")
    print(f"Dataset: {results['dataset']}")

    print(f"\nRelevant logs: {len(results['relevant_logs'])}")
    print(f"Uncertain logs: {len(results['uncertain_logs'])}")
    print(f"Rejected logs: {len(results['rejected_logs'])}")
    print(f"Context logs: {len(results['context_logs'])}")

    print("\nRELEVANT LOGS")
    for log in results["relevant_logs"]:
        print(f"{log['log_id']}: {log['message']}")

    print("\nCONTEXT LOGS")
    for log in results["context_logs"]:
        print(
            f"{log['log_id']} | "
            f"{log['dataset']} | "
            f"{log['line_number']} | "
            f"{log['message']}"
        )


if __name__ == "__main__":
    main()
