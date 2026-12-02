
from backend.app.retrieval.hybrid_search import hybrid_search
from backend.app.graders.document_relevance import grade_document


def main():
    question = "What caused a connection timeout?"

    results = hybrid_search(
        query=question,
        top_k=5,
        candidate_k=100
    )

    print(f"\nQuestion: {question}\n")

    for log in results:
        grade = grade_document(
            question=question,
            document=log["message"]
        )

        print(f"Log ID: {log['log_id']}")
        print(f"Dataset: {log['dataset']}")
        print(f"Message: {log['message']}")
        print(f"Relevance: {grade.relevance}")
        print(f"Reason: {grade.reason}")
        print("-" * 60)


if __name__ == "__main__":
    main()
