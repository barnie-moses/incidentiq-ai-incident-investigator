
from backend.app.graders.document_relevance import grade_document


def main():
    question = "What caused a ZooKeeper session timeout?"

    documents = [
        {
            "log_id": 31275,
            "message": (
                "Expiring session 0x14ed93111f20020, "
                "timeout of 10000ms exceeded"
            )
        },
        {
            "log_id": 30595,
            "message": (
                "Established session 0x14ee3e057ed002c "
                "with negotiated timeout 10000 "
                "for client /10.10.34.19:43049"
            )
        }
    ]

    for document in documents:
        result = grade_document(
            question=question,
            document=document["message"]
        )

        print(f"\nLog ID: {document['log_id']}")
        print(f"Message: {document['message']}")
        print(f"Relevance: {result.relevance}")
        print(f"Reason: {result.reason}")
        print("-" * 60)


if __name__ == "__main__":
    main()
