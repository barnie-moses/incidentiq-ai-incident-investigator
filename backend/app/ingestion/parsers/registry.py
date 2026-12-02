
from backend.app.ingestion.parsers.base_parser import BaseLogParser
from backend.app.ingestion.parsers.bgl_parser import BGLParser
from backend.app.ingestion.parsers.android_parser import AndroidParser
from backend.app.ingestion.parsers.apache_parser import ApacheParser


PARSERS: dict[str, BaseLogParser] = {
    "BGL": BGLParser(),
    "Android": AndroidParser(),
    "Apache": ApacheParser(),
}


def get_parser(dataset: str) -> BaseLogParser:
    """Return the parser registered for a dataset."""

    parser = PARSERS.get(dataset)

    if parser is None:
        raise ValueError(
            f"No parser registered for dataset: {dataset}. "
            f"Available parsers: {', '.join(PARSERS)}"
        )

    return parser
