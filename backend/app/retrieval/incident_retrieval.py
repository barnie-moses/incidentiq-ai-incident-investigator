
from backend.app.retrieval.graded_search import graded_search
from backend.app.retrieval.context_retrieval import retrieve_log_context


def retrieve_incident_evidence(
    query: str,
    dataset: str | None = None,
    top_k: int = 5,
    candidate_k: int = 100,
    context_window: int = 5
) -> dict:
    """
    Retrieve relevant incident logs and their surrounding context.
    """

    # Step 1: Retrieve and grade logs
    graded_results = graded_search(
        query=query,
        dataset=dataset,
        top_k=top_k,
        candidate_k=candidate_k
    )

    relevant_logs = graded_results["relevant"]

    # Step 2: Retrieve surrounding logs
    context_logs = {}

    for log in relevant_logs:
        neighbors = retrieve_log_context(
            log_id=log["log_id"],
            window=context_window
        )

        for neighbor in neighbors:
            context_logs[neighbor["log_id"]] = neighbor

    # Step 3: Return incident evidence
    return {
        "question": query,
        "dataset": dataset,
        "relevant_logs": relevant_logs,
        "uncertain_logs": graded_results["uncertain"],
        "rejected_logs": graded_results["rejected"],
        "context_logs": list(context_logs.values())
    }
