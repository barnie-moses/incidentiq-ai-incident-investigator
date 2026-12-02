
from backend.app.agents.state import IncidentState
from backend.app.agents.nodes import (
    retrieve_evidence,
    investigate_incident
)


def main():

    state = IncidentState(
        question="What caused a connection timeout?",
        dataset="Zookeeper"
    )

    # First retrieve evidence
    evidence = retrieve_evidence(state)

    # Update the Pydantic state
    state = state.model_copy(update=evidence)

    # Investigate the incident
    result = investigate_incident(state)

    print("\nINCIDENT INVESTIGATION")
    print("-" * 50)
    print(result["investigation"])


if __name__ == "__main__":
    main()
