from datetime import datetime
from sqlalchemy import select
from backend.app.db.models import InvestigationEvidence, LogRecord
from backend.app.schemas.evidence import EvidenceLog


def save_evidence(db, investigation_id: int, result: dict):
    """Save the exact evidence used, in the investigation's transaction."""
    relevant = result.get("relevant_logs") or []
    context = result.get("context_logs") or []
    ids = {row["log_id"] for row in relevant + context}
    sources = {row.id: row for row in db.scalars(
        select(LogRecord).where(LogRecord.id.in_(ids))
    )} if ids else {}

    def snapshot(row):
        data = {key: row.get(key) for key in EvidenceLog.model_fields}
        if isinstance(data["timestamp"], datetime):
            data["timestamp"] = data["timestamp"].isoformat()
        source = sources.get(row["log_id"])
        # Never replace historical evidence with current dataset content.
        if source and source.dataset == row.get("dataset") and source.message == row["message"]:
            data.update(source_file=source.source_file, line_number=source.line_number,
                        raw_log=source.raw_log)
        return EvidenceLog.model_validate(data).model_dump(mode="json")

    db.add(InvestigationEvidence(
        investigation_id=investigation_id,
        relevant_logs=[snapshot(row) for row in relevant],
        context_logs=[snapshot(row) for row in context],
    ))
