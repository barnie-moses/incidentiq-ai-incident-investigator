
from backend.app.retrieval.dense_search import dense_search
from backend.app.retrieval.bm25_search import bm25_search
from backend.app.retrieval.rrf import reciprocal_rank_fusion


def main():
    query = "What caused a connection timeout?"

    dense_results = dense_search(query, top_k=100)
    bm25_results = bm25_search(query, top_k=100)

    fused_results = reciprocal_rank_fusion(
        result_lists=[dense_results, bm25_results],
        top_k=200
    )

    target_ids = {31275, 31331}

    for name, results in [
        ("Dense Search", dense_results),
        ("BM25", bm25_results),
        ("RRF", fused_results)
    ]:
        print(f"\n{name}: {len(results)} results")

        for rank, result in enumerate(results, start=1):
            if result["log_id"] in target_ids:
                print(f"Rank: {rank}")
                print(f"Log ID: {result['log_id']}")
                print(f"Message: {result['message']}")
                print("-" * 50)


if __name__ == "__main__":
    main()
