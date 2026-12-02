
import hashlib

from sqlalchemy import text
from sqlalchemy.orm import Session


def _dataset_lock_key(dataset: str) -> int:
    """
    Generate a stable PostgreSQL advisory lock key
    for a dataset.

    The same dataset always produces the same key.
    """
    normalized_dataset = dataset.strip().lower()

    if not normalized_dataset:
        raise ValueError("Dataset name cannot be empty")

    lock_name = f"incidentiq:dataset:{normalized_dataset}"

    digest = hashlib.sha256(
        lock_name.encode("utf-8")
    ).digest()

    return int.from_bytes(
        digest[:8],
        byteorder="big",
        signed=True
    )


def acquire_dataset_shared_lock(
    session: Session,
    dataset: str
) -> None:
    """
    Acquire a shared transaction-level advisory lock.

    Multiple sessions can hold shared locks
    for the same dataset simultaneously.
    """
    key = _dataset_lock_key(dataset)

    session.execute(
        text("SELECT pg_advisory_xact_lock_shared(:key)"),
        {"key": key}
    )


def acquire_dataset_exclusive_lock(
    session: Session,
    dataset: str
) -> None:
    """
    Acquire an exclusive transaction-level advisory lock.

    Conflicts with shared and exclusive locks
    for the same dataset.
    """
    key = _dataset_lock_key(dataset)

    session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"),
        {"key": key}
    )
