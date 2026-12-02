
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.evidence_fingerprint_service import (
    generate_evidence_fingerprint,
)
from backend.app.services.semantic_cache_validator import (
    find_valid_semantic_cache,
)


def main():
    questions = [
        "How can I prevent connection timeouts?",
        "How many connections timed out?",
        "What caused the server to crash?",
    ]

    with Session(engine) as db:
        fingerprint = generate_evidence_fingerprint(
            db,
            "Zookeeper",
        )

        for question in questions:
            result = find_valid_semantic_cache(
                db=db,
                question=question,
                dataset="Zookeeper",
                evidence_fingerprint=fingerprint,
            )

            print("\nQuestion:", question)
            print(
                "Matched investigation:",
                result.id if result else None,
            )


if __name__ == "__main__":
    main()
