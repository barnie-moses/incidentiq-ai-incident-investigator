
from langgraph.graph import StateGraph, START, END

from backend.app.agents.state import IncidentState
from backend.app.agents.nodes import (
    retrieve_evidence,
    investigate_incident,
    verify_grounding,
    insufficient_evidence,
    revise_investigation,
    generate_final_report,
    reject_investigation
)
from backend.app.agents.routing import (
    route_after_retrieval,
    route_after_grounding
)


def build_graph():

    builder = StateGraph(IncidentState)

    # Register nodes
    builder.add_node("retrieve_evidence", retrieve_evidence)
    builder.add_node("investigate_incident", investigate_incident)
    builder.add_node("verify_grounding", verify_grounding)
    builder.add_node("insufficient_evidence", insufficient_evidence)
    builder.add_node("revise_investigation", revise_investigation)
    builder.add_node("generate_final_report", generate_final_report)
    builder.add_node("reject_investigation", reject_investigation)

    # Start with evidence retrieval
    builder.add_edge(START, "retrieve_evidence")

    # First routing decision
    builder.add_conditional_edges(
        "retrieve_evidence",
        route_after_retrieval,
        {
            "investigate": "investigate_incident",
            "insufficient_evidence": "insufficient_evidence"
        }
    )

    # Investigate and verify
    builder.add_edge("investigate_incident", "verify_grounding")

    # Second routing decision
    
    
    builder.add_conditional_edges(
        "verify_grounding",
        route_after_grounding,
        {
            "accepted": "generate_final_report",
            "revise": "revise_investigation",
            "rejected": "reject_investigation"
        }
    )

    builder.add_edge("reject_investigation", END)

    # Verify the revised investigation again
    builder.add_edge("revise_investigation", "verify_grounding")

    # Stop if there is insufficient evidence
    builder.add_edge("insufficient_evidence", END)

    return builder.compile()


graph = build_graph()
