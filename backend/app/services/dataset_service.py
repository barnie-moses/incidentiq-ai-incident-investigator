from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.db.models import LogRecord


def get_available_datasets() -> list[str]:
    """
    Return unique dataset names stored in PostgreSQL.
    """

    with Session(engine) as db:
        statement = (
            select(LogRecord.dataset)
            .distinct()
            .order_by(LogRecord.dataset)
        )

        datasets = db.scalars(statement).all()

    return list(datasets)