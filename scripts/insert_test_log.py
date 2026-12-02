
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from backend.app.db.database import engine
from backend.app.db.models import LogRecord
from backend.app.ingestion.parsers.all_loghub import parse_line
from backend.app.ingestion.normalizer import normalize_log
from backend.app.services.dataset_lock_service import (
    acquire_dataset_exclusive_lock,
)


def main():
    path = Path("data/raw/loghub/Android/Android_2k.log")

    with path.open(encoding="utf-8") as file:
        raw_log = file.readline().rstrip("\r\n")

    # Step 1: Parse the raw log.
    result = parse_line(
        "Android",
        raw_log,
        1,
        str(path)
    )

    # Step 2: Normalize into our Pydantic model.
    event = normalize_log(result)

    # Step 3: Prepare the insert statement.
    statement = (
        insert(LogRecord)
        .values(event.model_dump())
        .on_conflict_do_nothing(
            constraint="uq_log_source_line"
        )
        .returning(LogRecord.id)
    )

    # Step 4: Acquire exclusive lock and insert.
    with Session(engine) as session:
        acquire_dataset_exclusive_lock(
            session,
            event.dataset
        )

        log_id = session.execute(
            statement
        ).scalar_one_or_none()

        session.commit()

    if log_id is None:
        print("Log already exists. Duplicate skipped.")
    else:
        print(f"Inserted log record with ID: {log_id}")


if __name__ == "__main__":
    main()
