
from pathlib import Path
from collections.abc import Iterator


def load_text(file_path: str | Path) -> Iterator[tuple[int, str]]:
    """Read a raw log file one line at a time."""

    path = Path(file_path)

    with path.open("r", encoding="utf-8", errors="replace") as file:
        for line_number, line in enumerate(file, start=1):
            yield line_number, line.rstrip("\r\n")
