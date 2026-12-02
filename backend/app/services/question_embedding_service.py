
from sentence_transformers import SentenceTransformer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import (
    Investigation,
    InvestigationQuestionEmbedding,
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"

model = SentenceTransformer(MODEL_NAME)


def save_question_embedding(
    db: Session,
    investigation_id: int,
) -> InvestigationQuestionEmbedding:

    investigation = db.get(
        Investigation,
        investigation_id
    )

    if investigation is None:
        raise ValueError(
            f"Investigation {investigation_id} not found"
        )

    statement = select(
        InvestigationQuestionEmbedding
    ).where(
        InvestigationQuestionEmbedding.investigation_id
        == investigation_id,
        InvestigationQuestionEmbedding.model_name
        == MODEL_NAME
    )

    existing = db.scalar(statement)

    if existing is not None:
        return existing

    embedding = model.encode(
        investigation.question,
        normalize_embeddings=True
    ).tolist()

    record = InvestigationQuestionEmbedding(
        investigation_id=investigation_id,
        embedding=embedding,
        model_name=MODEL_NAME
    )

    db.add(record)
    db.flush()

    return record
