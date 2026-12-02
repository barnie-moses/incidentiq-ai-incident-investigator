
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import LogRecord


def retrieve_log_context(
    log_id: int,
    window: int = 5
) -> list[dict]:
    """
    Retrieve logs surrounding a specific log
    within the same source file.
    """

    if window < 0:
        raise ValueError("window must be non-negative")

    with Session(engine) as session:

        # Find the target log
        target = session.get(LogRecord, log_id)

        if target is None:
            return []

        # Find neighboring logs in the same source file
        statement = (
            select(LogRecord)
            .where(
                LogRecord.dataset == target.dataset,
                LogRecord.source_file == target.source_file,
                LogRecord.line_number >= target.line_number - window,
                LogRecord.line_number <= target.line_number + window
            )
            .order_by(LogRecord.line_number)
        )

        logs = session.scalars(statement).all()

        return [
            {
                "log_id": log.id,
                "dataset": log.dataset,
                "timestamp": log.timestamp,
                "component": log.component,
                "level": log.level,
                "message": log.message,
                "source_file": log.source_file,
                "line_number": log.line_number,
                "is_target": log.id == log_id
            }
            for log in logs
        ]
