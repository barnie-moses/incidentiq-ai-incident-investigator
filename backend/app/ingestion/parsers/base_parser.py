
from abc import ABC, abstractmethod

from backend.app.schemas.log_event import LogEvent


class BaseLogParser(ABC):
    """Common interface for all log parsers."""

    @abstractmethod
    def parse(
        self,
        raw_log: str,
        line_number: int,
        source_file: str,
    ) -> LogEvent:
        """Convert a raw log line into a LogEvent."""
        pass
