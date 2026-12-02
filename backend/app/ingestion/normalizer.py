
from datetime import datetime, timezone

from backend.app.ingestion.parsers.all_loghub import ParseResult
from backend.app.schemas.log_event import LogEvent


def normalize_log(result: ParseResult) -> LogEvent:
    fields = result.fields

    # 1. Extract the message
    message = fields.get("Content", result.raw_log)

    # 2. Extract common fields
    component = fields.get("Component") or fields.get("Program")
    node = fields.get("Node")
    level = fields.get("Level")
    label = fields.get("Label")

    # 3. Convert numeric fields
    def to_int(value):
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    pid = to_int(fields.get("Pid") or fields.get("PID"))
    tid = to_int(fields.get("Tid"))

    # 4. Preserve the original timestamp
    date = fields.get("Date")
    time = fields.get("Time")
    month = fields.get("Month")
    day = fields.get("Day")

    if date and time:
        original_timestamp = f"{date} {time}"
    elif month and day and time:
        original_timestamp = f"{month} {day} {time}"
    else:
        original_timestamp = time or fields.get("Timestamp")

    # 5. Parse timestamps when the format is known
    timestamp = None

    if result.parsed:
        if result.dataset in {"Hadoop", "OpenStack", "Zookeeper"}:
            try:
                timestamp = datetime.strptime(
                    original_timestamp,
                    "%Y-%m-%d %H:%M:%S,%f"
                    if result.dataset != "OpenStack"
                    else "%Y-%m-%d %H:%M:%S.%f"
                ).replace(tzinfo=timezone.utc)
            except (ValueError, TypeError):
                pass

        elif result.dataset == "Windows":
            try:
                timestamp = datetime.strptime(
                    original_timestamp,
                    "%Y-%m-%d %H:%M:%S"
                ).replace(tzinfo=timezone.utc)
            except (ValueError, TypeError):
                pass

        elif result.dataset == "BGL":
            try:
                timestamp = datetime.fromtimestamp(
                    int(fields["Timestamp"]),
                    tz=timezone.utc
                )
            except (ValueError, KeyError, OverflowError, OSError):
                pass

    # 6. Preserve dataset-specific fields
    common_fields = {
        "Content", "Component", "Program", "Node",
        "Level", "Label", "Pid", "PID", "Tid",
        "Date", "Time", "Month", "Day", "Timestamp"
    }

    extra_fields = {
        key: value
        for key, value in fields.items()
        if key not in common_fields
    }

    # 7. Return the normalized event
    return LogEvent(
        dataset=result.dataset,
        source_file=result.source_file,
        line_number=result.line_number,
        raw_log=result.raw_log,
        timestamp=timestamp,
        original_timestamp=original_timestamp,
        node=node,
        component=component,
        level=level,
        pid=pid,
        tid=tid,
        message=message,
        label=label,
        parse_status="parsed" if result.parsed else "raw_only",
        extra_fields=extra_fields,
    )
