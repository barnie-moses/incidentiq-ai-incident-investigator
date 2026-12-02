
import re
from datetime import datetime

from backend.app.ingestion.parsers.base_parser import BaseLogParser
from backend.app.schemas.log_event import LogEvent


class BGLParser(BaseLogParser):
    """ 
    Parser for BGL logs.
    This class is responsible for parsing BGL log lines into structured LogEvent objects.
    Patterns are defined to match the specific format of BGL logs.
    """
    PATTERN = re.compile(
        r"^(?P<label>\S+)\s+"
        r"(?P<timestamp>\d+)\s+"
        r"(?P<date>\S+)\s+"
        r"(?P<node>\S+)\s+"
        r"(?P<time>\S+)\s+"
        r"(?P<node_repeat>\S+)\s+"
        r"(?P<type>\S+)\s+"
        r"(?P<component>\S+)\s+"
        r"(?P<level>\S+)\s+"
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
                f"Unable to parse BGL log at line {line_number}"
            )

        data = match.groupdict()

        return LogEvent(
            timestamp=datetime.fromtimestamp(
                int(data["timestamp"])
            ),
            original_timestamp=data["time"],
            node=data["node"],
            component=data["component"],
            level=data["level"],
            message=data["message"],
            label=data["label"],
            source_file=source_file,
            line_number=line_number,
            raw_log=raw_log,
        )
