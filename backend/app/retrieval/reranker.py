
import re


FAILURE_TERMS = {
    "error", "failed", "failure", "exception",
    "timeout", "timed out", "exceeded",
    "expired", "refused", "unavailable",
    "disconnected"
}

FAILURE_LEVELS = {"ERROR", "FATAL", "CRITICAL"}


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_.-]+", text.lower()))


def rerank_failures(
    query: str,
    results: list[dict],
    top_k: int = 5
) -> list[dict]:

    query_tokens = tokenize(query)

    stop_words = {
        "what", "why", "how", "when", "where",
        "a", "an", "the", "is", "are",
        "was", "were", "caused", "cause"
    }

    query_tokens -= stop_words

    reranked = []

    for result in results:
        message = (result.get("message") or "").lower()
        level = (result.get("level") or "").upper()

        message_tokens = tokenize(message)

        # Reward matches with the user's technical terms
        matched_terms = query_tokens & message_tokens
        query_boost = len(matched_terms) * 0.01

        # Give extra importance to failure terms mentioned in the query
        failure_query_terms = query_tokens & FAILURE_TERMS
        matched_failure_terms = failure_query_terms & message_tokens

        failure_query_boost = len(matched_failure_terms) * 0.02

        # Reward failure evidence
        failure_matches = sum(
            bool(re.search(
                rf"\b{re.escape(term)}\b",
                message
            ))
            for term in FAILURE_TERMS
        )

        failure_boost = min(failure_matches, 3) * 0.005

        level_boost = (
            0.005 if level in FAILURE_LEVELS else 0
        )

        final_score = (
        result["rrf_score"]
        + query_boost
        + failure_query_boost
        + failure_boost
        + level_boost
        )

        reranked.append({
        **result,
        "matched_terms": sorted(matched_terms),
        "matched_failure_terms": sorted(matched_failure_terms),
        "failure_matches": failure_matches,
        "final_score": final_score
        })

    return sorted(
        reranked,
        key=lambda item: item["final_score"],
        reverse=True
    )[:top_k]
