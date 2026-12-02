from backend.app.services.investigation_service import (
    run_investigation
)


def main():

    result = run_investigation(
        question="What caused a connection timeout?",
        dataset="Zookeeper"
    )

    print("\nINVESTIGATION SERVICE TEST")
    print("-" * 50)

    print("Question:", result["question"])
    print("Dataset:", result["dataset"])
    print("Grounding verdict:", result.get("grounding_verdict"))
    print("Is grounded:", result.get("is_grounded"))
    print("Revision count:", result.get("revision_count"))

    print("\nFINAL REPORT")
    print("-" * 50)
    print(result.get("final_report"))

    assert result["question"] == "What caused a connection timeout?"
    assert result["dataset"] == "Zookeeper"
    assert result.get("final_report") is not None

    print("\nInvestigation service test passed!")


if __name__ == "__main__":
    main()