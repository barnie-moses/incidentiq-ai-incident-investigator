
import re

from backend.app.schemas.log_event import LogEvent
from backend.app.ingestion.parsers.base_parser import BaseLogParser



class AndroidParser(BaseLogParser):
    PATTERN = re.compile(
        r"^(?P<date>\d{2}-\d{2})\s+"
        r"(?P<time>\d{2}:\d{2}:\d{2}\.\d{3})\s+"
        r"(?P<pid>\d+)\s+"
        r"(?P<tid>\d+)\s+"
        r"(?P<level>[VDIWEFAS])\s+"
        r"(?P<component>[^:]+):\s*"
        r"(?P<message>.*)$"
    )

    def parse(
        self,
        raw_log: str,
        line_number: int,
        source_file: str,
    ) -> LogEvent:

        match = self.PATTERN.match(raw_log)

        if match is None:
            raise ValueError(
                f"Unable to parse Android log at line {line_number}"
            )

        data = match.groupdict()

        return LogEvent(
            timestamp=None,
            original_timestamp=(
                f"{data['date']} {data['time']}"
            ),
            pid=int(data["pid"]),
            tid=int(data["tid"]),
            level=data["level"],
            component=data["component"].strip(),
            message=data["message"],
            source_file=source_file,
            line_number=line_number,
            raw_log=raw_log,
        )
