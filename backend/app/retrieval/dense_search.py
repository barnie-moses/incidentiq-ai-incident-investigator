
from sqlalchemy import select
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer

from backend.app.db.database import engine
from backend.app.db.models import LogRecord, LogEmbedding


MODEL_NAME = "BAAI/bge-small-en-v1.5"


def dense_search(
    query: str,
    top_k: int = 5,
    dataset: str | None = None
):
    model = SentenceTransformer(MODEL_NAME)

    # Convert the user's question into an embedding
    query_embedding = model.encode(
        query,
        normalize_embeddings=True
    ).tolist()

    with Session(engine) as session:

        # Calculate cosine distance between embeddings
        distance = LogEmbedding.embedding.cosine_distance(
            query_embedding
        )

        # Build the SQL query
        statement = (
            select(
                LogRecord.id,
                LogRecord.dataset,
                LogRecord.timestamp,
                LogRecord.component,
                LogRecord.message,
                LogRecord.level,
                distance.label("distance")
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

        # Sort by similarity and limit results
        statement = (
            statement
            .order_by(distance)
            .limit(top_k)
        )

        # Execute the query
        results = session.execute(statement).all()

    # Return the results as dictionaries
    return [
        {
            "log_id": row.id,
            "dataset": row.dataset,
            "timestamp": row.timestamp,
            "component": row.component,
            "message": row.message,
            "level": row.level,
            "similarity": 1 - row.distance
        }
        for row in results
    ]
