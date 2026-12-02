
import csv
from pathlib import Path
from typing import Any, List

from backend.app.ingestion.loaders.text_loader import load_text
from backend.app.ingestion.parsers.bgl_parser import BGLParser


PROJECT_ROOT = Path(__file__).resolve().parent.parent

BGL_DIR = PROJECT_ROOT / "data" / "raw" / "loghub" / "BGL"

LOG_FILE = BGL_DIR / "BGL_2k.log"
CSV_FILE = BGL_DIR / "BGL_2k.log_structured.csv"


def validate_parser():
    parser = BGLParser()

    total = 0
    passed = 0
    failed = 0

    field_errors: Any = {}

    with CSV_FILE.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file:

        reference_rows = {
            int(row["LineId"]): row
            for row in csv.DictReader(file)
        }

    for line_number, raw_log in load_text(LOG_FILE):
        total += 1

        reference = reference_rows.get(line_number)

        if reference is None:
            print(f"Missing reference for line {line_number}")
            failed += 1
            continue

        try:
            event = parser.parse(
                raw_log=raw_log,
                line_number=line_number,
                source_file=str(LOG_FILE),
            )
        except ValueError as error:
            print(error)
            failed += 1
            continue

        fields: Any = {
            "Node": event.node,
            "Component": event.component,
            "Level": event.level,
            "Content": event.message,
            "Label": event.label,
            "Time": event.original_timestamp,
        }

        mismatches: List[str] = []

        for field, parsed_value in fields.items():

            expected_value = reference[field]

            if parsed_value != expected_value:
                mismatches.append(field)

                field_errors[field] = (
                    field_errors.get(field, 0) + 1
                )

        if mismatches:
            failed += 1

            if failed <= 10:
                print(
                    f"Line {line_number} mismatches: "
                    f"{mismatches}"
                )
        else:
            passed += 1

    print("\n=== BGL Parser Validation ===")
    print(f"Total raw records: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Accuracy: {passed / total:.2%}" if total else "Accuracy: N/A")

    print("\nField mismatch counts:")

    for field, count in field_errors.items():
        print(f"{field}: {count}")


if __name__ == "__main__":
    validate_parser()
