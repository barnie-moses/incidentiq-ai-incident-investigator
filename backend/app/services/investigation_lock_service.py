
import hashlib
from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

from backend.app.services.investigation_history_service import (
    normalize_question,
)


DEFAULT_LOCK_TIMEOUT_SECONDS = 30


class InvestigationLockTimeoutError(TimeoutError):
    """
    Raised when an investigation lock cannot be
    acquired within the configured timeout.
    """
    pass


def _investigation_lock_key(
    dataset: str,
    question: str,
    evidence_fingerprint: str,
    cache_version: str,
) -> int:
    """
    Generate a deterministic PostgreSQL advisory lock key.
    """

    normalized_dataset = dataset.strip().lower()
    normalized = normalize_question(question)

    if not normalized_dataset:
        raise ValueError("Dataset cannot be empty")

    if not normalized:
        raise ValueError("Question cannot be empty")

    lock_name = (
        f"incidentiq:investigation:"
        f"{normalized_dataset}:"
        f"{normalized}:"
        f"{evidence_fingerprint}:"
        f"{cache_version}"
    )

    digest = hashlib.sha256(
        lock_name.encode("utf-8")
    ).digest()

    return int.from_bytes(
        digest[:8],
        byteorder="big",
        signed=True,
    )


@contextmanager
def investigation_lock(
    engine: Engine,
    dataset: str,
    question: str,
    evidence_fingerprint: str,
    cache_version: str,
    timeout_seconds: float = DEFAULT_LOCK_TIMEOUT_SECONDS,
):
    """
    Acquire a PostgreSQL session-level advisory lock.

    The timeout limits how long PostgreSQL waits
    to acquire the lock.

    The lock remains held until the context exits.
    """

    if timeout_seconds <= 0:
        raise ValueError(
            "Lock timeout must be greater than zero"
        )

    key = _investigation_lock_key(
        dataset=dataset,
        question=question,
        evidence_fingerprint=evidence_fingerprint,
        cache_version=cache_version,
    )

    timeout_ms = max(1, int(timeout_seconds * 1000))

    with engine.connect() as connection:

        lock_acquired = False

        try:
            # Apply timeout only to the acquisition
            # transaction, not the entire investigation.
            connection.execute(
                text(
                    "SELECT set_config("
                    "'lock_timeout', :timeout, true)"
                ),
                {"timeout": f"{timeout_ms}ms"},
            )

            try:
                connection.execute(
                    text("SELECT pg_advisory_lock(:key)"),
                    {"key": key},
                )

            except DBAPIError as error:
                # PostgreSQL SQLSTATE 55P03:
                # lock_not_available (includes lock_timeout).
                sqlstate = (
                    getattr(error.orig, "sqlstate", None)
                    or getattr(error.orig, "pgcode", None)
                )

                if sqlstate == "55P03":
                    raise InvestigationLockTimeoutError(
                        "Timed out waiting for investigation "
                        f"lock after {timeout_seconds} seconds"
                    ) from error

                raise

            lock_acquired = True

            # End the transaction. The session-level
            # advisory lock remains held.
            connection.commit()

            yield

        finally:
            # A failed acquisition leaves its transaction
            # aborted. Roll back before any cleanup SQL.
            if connection.in_transaction():
                connection.rollback()

            if lock_acquired:
                try:
                    released = connection.execute(
                        text(
                            "SELECT pg_advisory_unlock(:key)"
                        ),
                        {"key": key},
                    ).scalar_one()

                    if not released:
                        raise RuntimeError(
                            "Investigation advisory lock "
                            "was not held during cleanup"
                        )

                    connection.commit()

                except Exception:
                    # Never return a potentially locked
                    # connection to the connection pool.
                    connection.invalidate()
                    raise
