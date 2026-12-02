
from backend.app.retrieval.graded_search import graded_search


def main():
    query = "What caused a connection timeout?"

    results = graded_search(
    query="What caused a session timeout?",
    top_k=5,
    candidate_k=100,
    dataset="Zookeeper"
    )

    print(f"\nQuestion: {query}")

    for category, logs in results.items():
        print(f"\n{category.upper()}: {len(logs)}")

        for log in logs:
            print(f"\nLog ID: {log['log_id']}")
            print(f"Dataset: {log['dataset']}")
            print(f"Message: {log['message']}")
            print(f"Reason: {log['relevance_reason']}")


if __name__ == "__main__":
    main()
