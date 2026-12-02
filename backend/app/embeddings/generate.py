
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer

from backend.app.db.database import engine
from backend.app.db.models import LogRecord, LogEmbedding
from backend.app.services.dataset_lock_service import (
    acquire_dataset_exclusive_lock,
)


MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 100


def generate_embeddings(limit=2000):
    model = SentenceTransformer(MODEL_NAME)

    with Session(engine) as session:
        datasets = session.scalars(
            select(LogRecord.dataset)
            .distinct()
            .order_by(LogRecord.dataset)
        ).all()

    if not datasets:
        print("No datasets found.")
        return

    total = 0
    base_quota, remainder = divmod(limit, len(datasets))

    for index, dataset in enumerate(datasets):
        quota = base_quota + (1 if index < remainder else 0)
        processed = 0

        print(f"\nDataset: {dataset} | Target: {quota}")

        while processed < quota:

            # Step 1: Fetch logs that need embeddings.
            with Session(engine) as session:
                existing = (
                    select(LogEmbedding.log_id)
                    .where(LogEmbedding.model_name == MODEL_NAME)
                )

                logs = session.scalars(
                    select(LogRecord)
                    .where(
                        LogRecord.dataset == dataset,
                        ~LogRecord.id.in_(existing)
                    )
                    .order_by(func.random())
                    .limit(min(BATCH_SIZE, quota - processed))
                ).all()

                # Copy the data before closing the session.
                log_data = [
                    (
                        log.id,
                        log.message or log.raw_log or ""
                    )
                    for log in logs
                ]

            if not log_data:
                break

            # Step 2: Generate embeddings without holding a lock.
            messages = [
                message for _, message in log_data
            ]

            vectors = model.encode(
                messages,
                batch_size=32,
                show_progress_bar=False
            )

            # Step 3: Acquire lock and insert embeddings.
            with Session(engine) as session:
                acquire_dataset_exclusive_lock(
                    session,
                    dataset
                )

                log_ids = [
                    log_id for log_id, _ in log_data
                ]

                # Recheck existing embeddings under the lock.
                existing_ids = set(
                    session.scalars(
                        select(LogEmbedding.log_id)
                        .where(
                            LogEmbedding.model_name == MODEL_NAME,
                            LogEmbedding.log_id.in_(log_ids)
                        )
                    ).all()
                )

                inserted = 0

                for (log_id, _), vector in zip(log_data, vectors):
                    if log_id in existing_ids:
                        continue

                    session.add(
                        LogEmbedding(
                            log_id=log_id,
                            embedding=vector.tolist(),
                            model_name=MODEL_NAME
                        )
                    )

                    inserted += 1

                session.commit()

            processed += inserted
            total += inserted

            print(
                f"  {dataset}: {processed}/{quota} new embeddings"
            )

            # Avoid an endless loop if another process
            # inserted all selected embeddings.
            if inserted == 0:
                print(
                    f"  {dataset}: selected embeddings "
                    "were already inserted."
                )
                break

    print(f"\nFinished. New embeddings: {total}")


if __name__ == "__main__":
    generate_embeddings(limit=2000)
