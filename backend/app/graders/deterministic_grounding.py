
import re
from datetime import datetime, timezone


# --------------------------------------------------
# 1. Verify log references
# --------------------------------------------------

def verify_log_references(
    investigation: str,
    relevant_logs: list[dict],
    context_logs: list[dict]
) -> dict:
    """
    Verify that cited log IDs exist in retrieved evidence.
    """

    available_ids = {
        str(log["log_id"])
        for log in relevant_logs + context_logs
        if log.get("log_id") is not None
    }

    citation_patterns = [
        r"\bLog\s+ID\s*:?\s*(\d+)\b",
        r"\bLog\s+IDs\s*:?\s*([\d,\s]+(?:and\s+\d+)?)",
        r"\bLogs?\s*:?\s*([\d,\s]+(?:and\s+\d+)?)"
    ]

    cited_ids = set()

    for pattern in citation_patterns:
        matches = re.findall(
            pattern,
            investigation,
            flags=re.IGNORECASE
        )

        for match in matches:
            cited_ids.update(re.findall(r"\d+", match))

    unsupported_ids = sorted(cited_ids - available_ids)

    has_citations = bool(cited_ids)

    return {
        "valid": has_citations and not unsupported_ids,
        "has_citations": has_citations,
        "cited_ids": sorted(cited_ids),
        "unsupported_ids": unsupported_ids
    }


# --------------------------------------------------
# 2. Verify log timestamps
# --------------------------------------------------

def verify_log_timestamps(
    investigation: str,
    relevant_logs: list[dict],
    context_logs: list[dict]
) -> dict:
    """
    Verify timestamps associated with log IDs.

    Supported examples:

    Log ID 31275 at 2015-07-29 21:34:48.001 UTC

    **Log ID 31275** at `2015-07-29 21:34:48.001 UTC`

    **Log ID 31275** (2015-07-29 21:34:48.001 UTC)
    """

    available_logs = {
        str(log["log_id"]): log
        for log in context_logs + relevant_logs
        if log.get("log_id") is not None
    }

    pattern = (
        r"\bLog\s+ID\s*:?\s*(\d+)"
        r"\*{0,2}\s*"
        r"(?:at\s+|\(\s*)"
        r"`?"
        r"(\d{4}-\d{2}-\d{2})"
        r"[ T]"
        r"(\d{2}:\d{2}:\d{2}(?:\.\d+)?)"
        r"\s*(UTC|Z|[+-]\d{2}:?\d{2})"
        r"`?\s*\)?"
    )

    matches = re.findall(
        pattern,
        investigation,
        flags=re.IGNORECASE
    )

    verified = []
    mismatches = []
    unverified = []

    for log_id, date, time, timezone_label in matches:

        claimed_timestamp = f"{date} {time} {timezone_label}"

        log = available_logs.get(log_id)

        if log is None or log.get("timestamp") is None:
            unverified.append({
                "log_id": log_id,
                "claimed_timestamp": claimed_timestamp,
                "reason": "Log or timestamp unavailable"
            })
            continue

        try:
            if timezone_label.upper() in ("UTC", "Z"):
                timezone_suffix = "+00:00"
            else:
                timezone_suffix = timezone_label

                if re.fullmatch(
                    r"[+-]\d{4}",
                    timezone_suffix
                ):
                    timezone_suffix = (
                        timezone_suffix[:3]
                        + ":"
                        + timezone_suffix[3:]
                    )

            claimed = datetime.fromisoformat(
                f"{date}T{time}{timezone_suffix}"
            )

            actual = log["timestamp"]

            if isinstance(actual, str):
                actual = datetime.fromisoformat(
                    actual.replace("Z", "+00:00")
                )

            if actual.tzinfo is None:
                unverified.append({
                    "log_id": log_id,
                    "claimed_timestamp": claimed_timestamp,
                    "reason": "Stored timestamp has no timezone"
                })
                continue

            claimed_utc = claimed.astimezone(timezone.utc)
            actual_utc = actual.astimezone(timezone.utc)

            if claimed_utc == actual_utc:
                verified.append(log_id)
            else:
                mismatches.append({
                    "log_id": log_id,
                    "claimed_timestamp": claimed_utc.isoformat(),
                    "actual_timestamp": actual_utc.isoformat()
                })

        except (ValueError, TypeError, AttributeError):
            unverified.append({
                "log_id": log_id,
                "claimed_timestamp": claimed_timestamp,
                "reason": "Invalid timestamp format"
            })

    return {
        "valid": not mismatches and not unverified,
        "verified_ids": verified,
        "mismatches": mismatches,
        "unverified": unverified
    }


# --------------------------------------------------
# 3. Verify log components
# --------------------------------------------------

def verify_log_components(
    investigation: str,
    relevant_logs: list[dict],
    context_logs: list[dict]
) -> dict:
    """
    Verify components associated with log IDs.

    Supports plain text and Markdown formatting.
    """

    available_logs = {
        str(log["log_id"]): log
        for log in context_logs + relevant_logs
        if log.get("log_id") is not None
    }

    pattern = (
        r"\bLog\s+ID\s*:?\s*(\d+)"
        r"\*{0,2}[^\n]*\n"
        r"\s*(?:[-*]\s*)?"
        r"\*{0,2}Component\*{0,2}"
        r":\*{0,2}\s*"
        r"([^\n]+)"
    )

    matches = re.findall(
        pattern,
        investigation,
        flags=re.IGNORECASE
    )

    verified = []
    mismatches = []
    unverified = []

    for log_id, claimed_component in matches:

        claimed_component = (
            claimed_component
            .strip()
            .strip("*` ")
            .strip()
        )

        log = available_logs.get(log_id)

        if log is None or log.get("component") is None:
            unverified.append({
                "log_id": log_id,
                "claimed_component": claimed_component,
                "reason": "Log or component unavailable"
            })
            continue

        actual_component = str(
            log["component"]
        ).strip()

        if claimed_component == actual_component:
            verified.append(log_id)
        else:
            mismatches.append({
                "log_id": log_id,
                "claimed_component": claimed_component,
                "actual_component": actual_component
            })

    return {
        "valid": not mismatches and not unverified,
        "verified_ids": verified,
        "mismatches": mismatches,
        "unverified": unverified
    }


# --------------------------------------------------
# 4. Verify timeline coverage
# --------------------------------------------------

def verify_timeline_coverage(
    investigation: str,
    timestamp_result: dict,
    component_result: dict
) -> dict:
    """
    Verify that every log ID in the Incident Timeline
    has a verified timestamp and component.
    """

    section_match = re.search(
        r"(?im)^\s*(?:#{1,6}\s*)?"
        r"(?:\d+\.\s*)?Incident Timeline\s*$",
        investigation
    )

    if section_match is None:
        return {
            "valid": False,
            "timeline_ids": [],
            "missing_timestamps": [],
            "missing_components": [],
            "reason": "Incident Timeline section is missing."
        }

    section_start = section_match.end()

    next_section = re.search(
        r"(?m)^\s*(?:#{1,6}\s+|\d+\.\s+[A-Za-z])",
        investigation[section_start:]
    )

    if next_section:
        timeline = investigation[
            section_start:
            section_start + next_section.start()
        ]
    else:
        timeline = investigation[section_start:]

    timeline_ids = set(
        re.findall(
            r"\bLog\s+ID\s*:?\s*(\d+)",
            timeline,
            flags=re.IGNORECASE
        )
    )

    verified_timestamps = set(
        timestamp_result["verified_ids"]
    )

    verified_components = set(
        component_result["verified_ids"]
    )

    missing_timestamps = sorted(
        timeline_ids - verified_timestamps
    )

    missing_components = sorted(
        timeline_ids - verified_components
    )

    valid = (
        bool(timeline_ids)
        and timestamp_result["valid"]
        and component_result["valid"]
        and not missing_timestamps
        and not missing_components
    )

    if valid:
        reason = (
            "All timeline events have verified "
            "timestamps and components."
        )
    elif not timeline_ids:
        reason = (
            "Incident Timeline is missing "
            "or contains no log IDs."
        )
    else:
        reason = (
            "Some timeline events are missing "
            "verified timestamps or components."
        )

    return {
        "valid": valid,
        "timeline_ids": sorted(timeline_ids),
        "missing_timestamps": missing_timestamps,
        "missing_components": missing_components,
        "reason": reason
    }


# --------------------------------------------------
# 5. Verify log messages
# --------------------------------------------------

def verify_log_messages(
    investigation: str,
    relevant_logs: list[dict],
    context_logs: list[dict]
) -> dict:
    """
    Verify that each timeline event contains the
    actual message stored for its log ID.

    Uses substring matching after normalization.
    """

    available_logs = {
        str(log["log_id"]): log
        for log in context_logs + relevant_logs
        if log.get("log_id") is not None
    }

    section_match = re.search(
        r"(?im)^\s*(?:#{1,6}\s*)?"
        r"(?:\d+\.\s*)?Incident Timeline\s*$",
        investigation
    )

    if section_match is None:
        return {
            "valid": False,
            "verified_ids": [],
            "mismatches": [],
            "unverified": [],
            "missing_messages": [],
            "reason": "Incident Timeline section is missing."
        }

    timeline = investigation[section_match.end():]

    next_section = re.search(
        r"(?m)^\s*(?:#{1,6}\s+|\d+\.\s+[A-Za-z])",
        timeline
    )

    if next_section:
        timeline = timeline[:next_section.start()]

    log_matches = list(
        re.finditer(
            r"\bLog\s+ID\s*:?\s*(\d+)",
            timeline,
            flags=re.IGNORECASE
        )
    )

    verified = []
    mismatches = []
    unverified = []

    for index, match in enumerate(log_matches):

        log_id = match.group(1)

        start = match.start()

        if index + 1 < len(log_matches):
            end = log_matches[index + 1].start()
        else:
            end = len(timeline)

        entry = timeline[start:end]

        log = available_logs.get(log_id)

        if log is None or log.get("message") is None:
            unverified.append({
                "log_id": log_id,
                "reason": "Log or message unavailable"
            })
            continue

        actual_message = str(log["message"]).strip()

        event_match = re.search(
            r"(?im)^\s*(?:[-*]\s*)?"
            r"\*{0,2}Event\*{0,2}"
            r":\*{0,2}\s*(.+)$",
            entry
        )

        if event_match is None:
            unverified.append({
                "log_id": log_id,
                "reason": "Event field is missing"
            })
            continue

        claimed_message = event_match.group(1).strip()

        claimed_normalized = " ".join(
            claimed_message.strip("*` ").split()
        )

        actual_normalized = " ".join(
            actual_message.split()
        )

        # Ignore optional final periods
        claimed_normalized = claimed_normalized.rstrip(".")
        actual_normalized = actual_normalized.rstrip(".")

        if actual_normalized in claimed_normalized:
            verified.append(log_id)
        else:
            mismatches.append({
                "log_id": log_id,
                "claimed_message": claimed_message,
                "actual_message": actual_message
            })

    timeline_ids = {
        match.group(1)
        for match in log_matches
    }

    missing_messages = sorted(
        timeline_ids - set(verified)
    )

    valid = (
        bool(timeline_ids)
        and not mismatches
        and not unverified
        and not missing_messages
    )

    return {
        "valid": valid,
        "verified_ids": verified,
        "mismatches": mismatches,
        "unverified": unverified,
        "missing_messages": missing_messages,
        "reason": (
            "All timeline event messages match retrieved logs."
            if valid
            else "Some timeline event messages are missing "
                 "or do not match retrieved logs."
        )
    }
