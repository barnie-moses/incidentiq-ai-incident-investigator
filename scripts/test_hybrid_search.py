
from backend.app.retrieval.hybrid_search import hybrid_search


def main():
    query = "What caused a connection timeout?"

    results = hybrid_search(
        query=query,
        top_k=5,
        candidate_k=20
    )

    print(f"\nQuery: {query}\n")

    for rank, result in enumerate(results, start=1):
        print(f"Rank: {rank}")
        print(f"Log ID: {result['log_id']}")
        print(f"Dataset: {result['dataset']}")
        print(f"Level: {result['level']}")
        print(f"RRF Score: {result['rrf_score']:.6f}")
        print(f"Failure Matches: {result.get('failure_matches', 'NOT FOUND')}")
        print(f"Final Score: {result.get('final_score', 'NOT FOUND')}")
        print(f"Message: {result['message']}")
        print(f"Matched Terms: {result['matched_terms']}")
        print("-" * 60)


if __name__ == "__main__":
    main()
