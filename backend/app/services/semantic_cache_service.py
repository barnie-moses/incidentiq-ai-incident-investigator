
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.cache_config import CACHE_VERSION
from backend.app.db.models import (
    Investigation,
    InvestigationQuestionEmbedding,
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"

model = SentenceTransformer(MODEL_NAME)


def embed_question(question: str) -> list[float]:
    """
    Generate a normalized embedding for a question.

    This function does not require a database session.
    """
    return model.encode(
        question,
        normalize_embeddings=True,
    ).tolist()


def find_similar_investigations(
    db: Session,
    question: str,
    dataset: str,
    evidence_fingerprint: str,
    cache_version: str = CACHE_VERSION,
    limit: int = 5,
    query_embedding: list[float] | None = None,
) -> list[dict]:
    """
    Find previously grounded investigations with
    semantically similar questions.
    """

    if query_embedding is None:
        query_embedding = embed_question(question)

    distance = (
        InvestigationQuestionEmbedding.embedding
        .cosine_distance(query_embedding)
    )

    statement = (
        select(
            Investigation.id,
            Investigation.question,
            distance.label("distance"),
        )
        .join(
            InvestigationQuestionEmbedding,
            InvestigationQuestionEmbedding.investigation_id
            == Investigation.id,
        )
        .where(
            Investigation.dataset == dataset,
            Investigation.evidence_fingerprint == evidence_fingerprint,
            Investigation.cache_version == cache_version,
            Investigation.cache_eligible.is_(True),
            Investigation.is_grounded.is_(True),
            Investigation.grounding_verdict == "grounded",
            Investigation.final_report.is_not(None),
            InvestigationQuestionEmbedding.model_name == MODEL_NAME,
        )
        .order_by(distance)
        .limit(limit)
    )

    results = db.execute(statement).all()

    return [
        {
            "investigation_id": row.id,
            "question": row.question,
            "similarity": 1 - row.distance,
        }
        for row in results
    ]
