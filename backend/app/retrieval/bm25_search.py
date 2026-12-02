
import re

from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import LogRecord, LogEmbedding


MODEL_NAME = "BAAI/bge-small-en-v1.5"


STOP_WORDS = {
    "what", "why", "how", "when", "where",
    "who", "which", "a", "an", "the",
    "is", "are", "was", "were", "do",
    "does", "did", "to", "of", "in",
    "on", "for", "and", "or", "caused",
    "cause"
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9_.-]+", text.lower())

    return [
        token
        for token in tokens
        if token not in STOP_WORDS
    ]


def bm25_search(
    query: str,
    top_k: int = 5,
    dataset: str | None = None
) -> list[dict]:
    """Search log messages using BM25 keyword ranking."""

    with Session(engine) as session:

        # Search the same logs currently available to Dense Search
        statement = (
            select(
                LogRecord.id,
                LogRecord.dataset,
                LogRecord.timestamp,
                LogRecord.component,
                LogRecord.message,
                LogRecord.level
            )
            .join(
                LogEmbedding,
                LogEmbedding.log_id == LogRecord.id
            )
            .where(LogEmbedding.model_name == MODEL_NAME)
        )

        # Filter by dataset if provided
        if dataset is not None:
            statement = statement.where(
                LogRecord.dataset == dataset
            )

        # Order logs consistently
        statement = statement.order_by(LogRecord.id)

        # Execute the query
        logs = session.execute(statement).all()

    if not logs or not query.strip():
        return []

    # Build the BM25 index
    corpus = [
        tokenize(log.message or "")
        for log in logs
    ]

    bm25 = BM25Okapi(corpus)

    # Tokenize the user's question
    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    # Calculate BM25 relevance scores
    scores = bm25.get_scores(query_tokens)

    # Rank logs by BM25 score
    ranked_indices = sorted(
        range(len(logs)),
        key=lambda i: scores[i],
        reverse=True
    )

    results = []

    for index in ranked_indices:
        if scores[index] <= 0:
            continue

        log = logs[index]

        results.append({
            "log_id": log.id,
            "dataset": log.dataset,
            "timestamp": log.timestamp,
            "component": log.component,
            "message": log.message,
            "level": log.level,
            "score": float(scores[index])
        })

        if len(results) >= top_k:
            break

    return results
