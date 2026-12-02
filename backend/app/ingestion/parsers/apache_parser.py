
import re
from datetime import datetime

from backend.app.ingestion.parsers.base_parser import BaseLogParser
from backend.app.schemas.log_event import LogEvent


class ApacheParser(BaseLogParser):
    PATTERN = re.compile(
        r"^\[(?P<timestamp>[^\]]+)\]\s+"
        r"\[(?P<level>[^\]]+)\]\s+"
        r"(?P<message>.*)$"
    )

    TIMESTAMP_FORMAT = "%a %b %d %H:%M:%S %Y"

    def parse(
        self,
        raw_log: str,
        line_number: int,
        source_file: str,
    ) -> LogEvent:

        match = self.PATTERN.match(raw_log)

        if match is None:
            raise ValueError(
                f"Unable to parse Apache log at line {line_number}"
            )

        data = match.groupdict()

        try:
            timestamp = datetime.strptime(
                data["timestamp"],
                self.TIMESTAMP_FORMAT,
            )
        except ValueError as error:
            raise ValueError(
                f"Invalid Apache timestamp at line {line_number}"
            ) from error

        return LogEvent(
            timestamp=timestamp,
            original_timestamp=data["timestamp"],
            node=None,
            component="Apache",
            level=data["level"].upper(),
            pid=None,
            tid=None,
            message=data["message"],
            label=None,
            source_file=source_file,
            line_number=line_number,
            raw_log=raw_log,
        )
