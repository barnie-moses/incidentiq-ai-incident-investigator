
from pathlib import Path

from backend.app.ingestion.pipeline import ingest_logs
from backend.app.ingestion.parsers.registry import PARSERS


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data" / "raw" / "loghub"


def main():

    for dataset in PARSERS:

        log_file = DATA_DIR / dataset / f"{dataset}_2k.log"

        if not log_file.exists():
            print(f"Missing file: {log_file}")
            continue

        print(f"\n=== Testing {dataset} ===")

        count = 0

        for event in ingest_logs(dataset, log_file):

            count += 1

            if count <= 2:
                print(event.model_dump_json(indent=2))

        print(f"Successfully parsed: {count}")


if __name__ == "__main__":
    main()
