
from typing import Literal

from backend.app.agents.state import IncidentState


def route_after_retrieval(
    state: IncidentState
) -> Literal["investigate", "insufficient_evidence"]:
    """
    Decide whether enough relevant evidence
    exists to begin an investigation.
    """

    if state.relevant_logs:
        return "investigate"

    return "insufficient_evidence"


def route_after_grounding(
    state: IncidentState
) -> Literal["accepted", "revise", "rejected"]:
    """
    Decide what happens after grounding verification.
    """

    if state.grounding_verdict == "grounded":
        return "accepted"

    if state.revision_count >= 2:
        return "rejected"

    return "revise"
