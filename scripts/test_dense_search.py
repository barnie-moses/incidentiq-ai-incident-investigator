
from backend.app.retrieval.dense_search import dense_search


def main():
    query = "What caused a connection timeout?"

    results = dense_search(query, top_k=5)

    print(f"\nQuery: {query}\n")

    for result in results:
        print(f"Log ID: {result['log_id']}")
        print(f"Dataset: {result['dataset']}")
        print(f"Level: {result['level']}")
        print(f"Similarity: {result['similarity']:.4f}")
        print(f"Message: {result['message']}")
        print("-" * 60)


if __name__ == "__main__":
    main()
