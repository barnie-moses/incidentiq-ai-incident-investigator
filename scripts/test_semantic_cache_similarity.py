
from sqlalchemy.orm import Session

from backend.app.db.database import engine
from backend.app.services.semantic_cache_service import (
    find_similar_investigations,
)


def main():
    questions = [
        "What caused a connection timeout?",
        "Why did the connection time out?",
        "Why did ZooKeeper sessions expire?",
        "How many ZooKeeper sessions expired?",
        "How can I prevent connection timeouts?",
        "What caused the server to crash?",
        "What errors occurred in the logs?",
    ]

    with Session(engine) as db:
        for question in questions:
            results = find_similar_investigations(
                db=db,
                question=question,
                dataset="Zookeeper",
                limit=1,
            )

            print(f"\nQuestion: {question}")

            if results:
                match = results[0]

                print(
                    f"Similarity: {match['similarity']:.4f}"
                )
                print(
                    f"Matched investigation: "
                    f"{match['investigation_id']}"
                )
            else:
                print("No matching investigations")


if __name__ == "__main__":
    main()
