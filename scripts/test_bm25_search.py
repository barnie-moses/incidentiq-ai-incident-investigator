
from backend.app.retrieval.bm25_search import bm25_search


def main():
    query = "What caused a connection timeout?"

    results = bm25_search(query, top_k=5)

    print(f"\nQuery: {query}\n")

    for result in results:
        print(f"Log ID: {result['log_id']}")
        print(f"Dataset: {result['dataset']}")
        print(f"Level: {result['level']}")
        print(f"BM25 Score: {result['score']:.4f}")
        print(f"Message: {result['message']}")
        print("-" * 60)


if __name__ == "__main__":
    main()
