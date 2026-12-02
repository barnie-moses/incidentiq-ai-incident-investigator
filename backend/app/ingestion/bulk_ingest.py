
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from backend.app.db.database import engine
from backend.app.db.models import LogRecord

from backend.app.ingestion.parsers.all_loghub import iter_dataset
from backend.app.ingestion.normalizer import normalize_log

from backend.app.services.dataset_lock_service import (
    acquire_dataset_exclusive_lock,
)


def insert_batch(events):
    if not events:
        return 0

    # Ensure all events belong to the same dataset.
    datasets = {event.dataset for event in events}

    if len(datasets) != 1:
        raise ValueError(
            "A batch must contain logs from exactly one dataset"
        )

    dataset = next(iter(datasets))

    records = [
        event.model_dump()
        for event in events
    ]

    statement = insert(LogRecord).values(records)

    statement = (
        statement
        .on_conflict_do_nothing(
            constraint="uq_log_source_line"
        )
        .returning(LogRecord.id)
    )

    with Session(engine) as session:
        # Protect this dataset during the batch insert.
        acquire_dataset_exclusive_lock(
            session,
            dataset
        )

        result = session.execute(statement)
        inserted_count = len(result.scalars().all())

        session.commit()

    return inserted_count


def load_dataset(
    dataset: str,
    path: Path,
    batch_size: int = 500
):
    batch = []
    total_processed = 0
    total_inserted = 0

    for result in iter_dataset(dataset, path):
        event = normalize_log(result)

        batch.append(event)
        total_processed += 1

        if len(batch) >= batch_size:
            inserted = insert_batch(batch)
            total_inserted += inserted
            batch.clear()

    # Insert any remaining logs.
    if batch:
        inserted = insert_batch(batch)
        total_inserted += inserted

    print(f"Dataset: {dataset}")
    print(f"Total processed: {total_processed}")
    print(f"New records inserted: {total_inserted}")
    print(f"Duplicates skipped: {total_processed - total_inserted}")

    return total_inserted


def main():
    data_dir = Path("data/raw/loghub")

    total_inserted = 0

    for dataset_dir in sorted(data_dir.iterdir()):
        if not dataset_dir.is_dir():
            continue

        dataset = dataset_dir.name
        log_path = dataset_dir / f"{dataset}_2k.log"

        if not log_path.is_file():
            continue

        print(f"\nProcessing {dataset}...")

        inserted = load_dataset(
            dataset=dataset,
            path=log_path,
            batch_size=500
        )

        total_inserted += inserted

    print("\nBulk ingestion completed.")
    print(f"Total new records inserted: {total_inserted}")


if __name__ == "__main__":
    main()
