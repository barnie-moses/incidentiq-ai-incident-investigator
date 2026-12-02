
from backend.app.retrieval.hybrid_search import hybrid_search
from backend.app.graders.document_relevance import grade_document


def graded_search(
    query: str,
    top_k: int = 5,
    candidate_k: int = 100,
    dataset: str | None = None
) -> dict:
    """
    Retrieve logs, optionally filter by dataset,
    and grade their relevance using Gemini.
    """

    # Retrieve logs using Hybrid Search
    results = hybrid_search(
        query=query,
        top_k=top_k,
        candidate_k=candidate_k,
        dataset=dataset
    )

    relevant = []
    uncertain = []
    rejected = []

    # Grade each retrieved log
    for log in results:
        grade = grade_document(
            question=query,
            document=log.get("message") or ""
        )

        graded_log = {
            **log,
            "relevance": grade.relevance,
            "relevance_reason": grade.reason
        }

        if grade.relevance == "relevant":
            relevant.append(graded_log)

        elif grade.relevance == "uncertain":
            uncertain.append(graded_log)

        else:
            rejected.append(graded_log)

    return {
        "relevant": relevant,
        "uncertain": uncertain,
        "rejected": rejected
    }
