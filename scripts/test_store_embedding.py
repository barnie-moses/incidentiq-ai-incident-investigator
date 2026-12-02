
from sqlalchemy import select
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer

from backend.app.db.database import engine
from backend.app.db.models import LogRecord, LogEmbedding
from backend.app.services.dataset_lock_service import (
    acquire_dataset_exclusive_lock,
)


def main():
    model_name = "BAAI/bge-small-en-v1.5"
    model = SentenceTransformer(model_name)

    # Step 1: Fetch a log.
    with Session(engine) as session:
        log = session.scalars(
            select(LogRecord)
            .order_by(LogRecord.id)
            .limit(1)
        ).first()

        if log is None:
            print("No logs found.")
            return

        log_id = log.id
        dataset = log.dataset
        message = log.message or log.raw_log or ""

    # Step 2: Generate embedding without holding a lock.
    embedding = model.encode(message).tolist()

    # Step 3: Lock the dataset before writing.
    with Session(engine) as session:
        acquire_dataset_exclusive_lock(
            session,
            dataset
        )

        # Confirm the log still exists in this dataset.
        current_log = session.scalar(
            select(LogRecord).where(
                LogRecord.id == log_id,
                LogRecord.dataset == dataset
            )
        )

        if current_log is None:
            print(f"Log ID {log_id} no longer exists.")
            return

        # Check for an existing embedding under the lock.
        existing = session.scalar(
            select(LogEmbedding).where(
                LogEmbedding.log_id == log_id,
                LogEmbedding.model_name == model_name
            )
        )

        if existing is not None:
            print(f"Embedding already exists for log ID {log_id}")
            return

        record = LogEmbedding(
            log_id=log_id,
            embedding=embedding,
            model_name=model_name
        )

        session.add(record)
        session.commit()

        print(f"Stored embedding for log ID: {log_id}")
        print(f"Embedding dimensions: {len(embedding)}")


if __name__ == "__main__":
    main()
