
from backend.app.retrieval.dense_search import dense_search
from backend.app.retrieval.bm25_search import bm25_search
from backend.app.retrieval.rrf import reciprocal_rank_fusion
from backend.app.retrieval.reranker import rerank_failures


def hybrid_search(
    query: str,
    top_k: int = 5,
    candidate_k: int = 20,
    dataset: str | None = None
) -> list[dict]:
    """Combine Dense Search and BM25 using RRF and reranking."""

    # Semantic search
    dense_results = dense_search(
        query=query,
        top_k=candidate_k,
        dataset=dataset
    )

    # Keyword search
    bm25_results = bm25_search(
        query=query,
        top_k=candidate_k,
        dataset=dataset
    )

    # Combine results using Reciprocal Rank Fusion
    fused_results = reciprocal_rank_fusion(
        result_lists=[dense_results, bm25_results],
        top_k=candidate_k * 2
    )

    # Rerank results based on the question and failure evidence
    reranked_results = rerank_failures(
        query=query,
        results=fused_results,
        top_k=top_k
    )

    return reranked_results
