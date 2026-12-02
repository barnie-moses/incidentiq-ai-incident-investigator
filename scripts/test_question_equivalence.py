
from backend.app.services.question_equivalence_service import (
    validate_question_equivalence,
)


def main():
    cached_question = "What caused a connection timeout?"

    questions = [
        "Why did the connection time out?",
        "How can I prevent connection timeouts?",
        "How many connections timed out?",
        "What caused the server to crash?",
    ]

    for question in questions:
        result = validate_question_equivalence(
            new_question=question,
            cached_question=cached_question,
        )

        print("\nNew question:", question)
        print("Equivalent:", result.equivalent)
        print("Reason:", result.reason)


if __name__ == "__main__":
    main()
