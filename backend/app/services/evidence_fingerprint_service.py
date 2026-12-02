
import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import LogRecord, LogEmbedding


def generate_evidence_fingerprint(
    db: Session,
    dataset: str
) -> str:
    """
    Generate a deterministic SHA-256 fingerprint
    using raw logs, parsed fields, and embeddings
    belonging to the selected dataset.
    """

    hasher = hashlib.sha256()

    # 1. Fingerprint the raw and parsed log records
    log_statement = (
        select(LogRecord)
        .where(LogRecord.dataset == dataset)
        .order_by(LogRecord.id)
    )

    for log in db.scalars(log_statement):

        record = {
            "id": log.id,
            "dataset": log.dataset,
            "timestamp": (
                log.timestamp.isoformat()
                if log.timestamp else None
            ),
            "original_timestamp": log.original_timestamp,
            "node": log.node,
            "component": log.component,
            "level": log.level,
            "pid": log.pid,
            "tid": log.tid,
            "message": log.message,
            "label": log.label,
            "source_file": log.source_file,
            "line_number": log.line_number,
            "raw_log": log.raw_log,
            "parse_status": log.parse_status,
            "extra_fields": log.extra_fields
        }

        encoded = json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False,
            default=str
        ).encode("utf-8")

        hasher.update(len(encoded).to_bytes(8, "big"))
        hasher.update(encoded)

    # 2. Fingerprint embeddings for the same dataset
    embedding_statement = (
        select(
            LogEmbedding.log_id,
            LogEmbedding.model_name,
            LogEmbedding.embedding
        )
        .join(
            LogRecord,
            LogEmbedding.log_id == LogRecord.id
        )
        .where(LogRecord.dataset == dataset)
        .order_by(
            LogEmbedding.log_id,
            LogEmbedding.model_name
        )
    )

    for log_id, model_name, embedding in db.execute(
        embedding_statement
    ):

        embedding_record = {
            "log_id": log_id,
            "model_name": model_name,
            "embedding": list(embedding)
        }

        encoded = json.dumps(
            embedding_record,
            sort_keys=True,
            ensure_ascii=False
        ).encode("utf-8")

        hasher.update(len(encoded).to_bytes(8, "big"))
        hasher.update(encoded)

    return hasher.hexdigest()
