
from collections.abc import Iterator
from pathlib import Path

from backend.app.ingestion.loaders.text_loader import load_text
from backend.app.ingestion.parsers.registry import get_parser
from backend.app.schemas.log_event import LogEvent


def ingest_logs(
    dataset: str,
    file_path: str | Path,
) -> Iterator[LogEvent]:
    """Read and parse logs from a dataset."""

    parser = get_parser(dataset)

    for line_number, raw_log in load_text(file_path):
        try:
            event = parser.parse(
                raw_log=raw_log,
                line_number=line_number,
                source_file=str(file_path),
            )

            yield event

        except ValueError as error:
            print(
                f"Failed to parse {dataset} "
                f"line {line_number}: {error}"
            )
