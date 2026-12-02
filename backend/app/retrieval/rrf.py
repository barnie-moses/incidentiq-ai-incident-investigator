
def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    k: int = 60,
    top_k: int = 5
) -> list[dict]:
    """Combine ranked retrieval results using RRF."""

    fused_results = {}

    for results in result_lists:
        seen = set()

        for rank, result in enumerate(results, start=1):
            log_id = result["log_id"]

            # Avoid counting duplicate logs within one result list
            if log_id in seen:
                continue

            seen.add(log_id)

            if log_id not in fused_results:
                fused_results[log_id] = {
                    **result,
                    "rrf_score": 0.0
                }

            # Preserve metadata from either retrieval method
            for field in ("timestamp", "component"):
                if fused_results[log_id].get(field) is None:
                    fused_results[log_id][field] = result.get(field)

            # Accumulate RRF scores
            fused_results[log_id]["rrf_score"] += (
                1 / (k + rank)
            )

    ranked_results = sorted(
        fused_results.values(),
        key=lambda result: result["rrf_score"],
        reverse=True
    )

    return ranked_results[:top_k]
