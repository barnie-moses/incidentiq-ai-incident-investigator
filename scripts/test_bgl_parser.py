
from pathlib import Path

from backend.app.ingestion.loaders.text_loader import load_text
from backend.app.ingestion.parsers.bgl_parser import BGLParser


PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOG_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "loghub"
    / "BGL"
    / "BGL_2k.log"
)


def main():
    parser = BGLParser()

    parsed_count = 0
    failed_count = 0

    for line_number, raw_log in load_text(LOG_FILE):

        try:
            event = parser.parse(
                raw_log=raw_log,
                line_number=line_number,
                source_file=str(LOG_FILE),
            )

            parsed_count += 1

            if parsed_count <= 5:
                print(event.model_dump_json(indent=2))

        except ValueError as error:
            failed_count += 1
            print(error)

    print(f"\nSuccessfully parsed: {parsed_count}")
    print(f"Failed: {failed_count}")


if __name__ == "__main__":
    main()
