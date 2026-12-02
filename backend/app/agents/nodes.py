from backend.app.core.investigation_defaults import TOP_K, CANDIDATE_K, CONTEXT_WINDOW

from backend.app.agents.state import IncidentState
from backend.app.retrieval.incident_retrieval import (
    retrieve_incident_evidence
)
from backend.app.graders.deterministic_grounding import (
    verify_log_references,
    verify_log_timestamps,
    verify_log_components,
    verify_timeline_coverage,
    verify_log_messages,
)
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.app.graders.deterministic_grounding import (
    verify_log_references,
    verify_log_timestamps,
    verify_log_components
)
from dotenv import load_dotenv

from backend.app.prompts.investigation import investigation_prompt
from backend.app.graders.grounding import grade_grounding
from backend.app.utils.retry import invoke_with_retry
from backend.app.prompts.revision import revision_prompt
from backend.app.core.llm import create_llm

def retrieve_evidence(state: IncidentState) -> dict:
    """
    Retrieve relevant logs and surrounding context
    for the incident investigation.
    """

    results = retrieve_incident_evidence(
        query=state.question,
        dataset=state.dataset,
        top_k=TOP_K,
        candidate_k=CANDIDATE_K,
        context_window=CONTEXT_WINDOW
    )

    return {
        "relevant_logs": results["relevant_logs"],
        "uncertain_logs": results["uncertain_logs"],
        "rejected_logs": results["rejected_logs"],
        "context_logs": results["context_logs"]
    }



def investigate_incident(state: IncidentState) -> dict:
    """
    Analyze retrieved logs using Gemini.
    """

    load_dotenv()

    # Do not investigate without evidence
    if not state.relevant_logs:
        return {
            "investigation": (
                "Insufficient evidence to investigate "
                "the incident."
            )
        }

    # Initialize Gemini
    llm = create_llm()

    # Build the investigation chain
    chain = investigation_prompt() | llm

    # Run the investigation
    response = invoke_with_retry(chain, {
    "question": state.question,
    "relevant_logs": state.relevant_logs,
    "context_logs": state.context_logs
    })


    
    # Extract text from Gemini's response
    if isinstance(response.content, str):
        investigation_text = response.content
    else:
        investigation_text = "\n".join(
            block["text"]
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return {
        "investigation": investigation_text
    }



def verify_grounding(state: IncidentState) -> dict:
    """
    Verify an investigation using deterministic
    log reference checks and LLM grounding.
    """

    if not state.investigation:
        return {
            "is_grounded": False,
            "grounding_verdict": None,
            "verification_reason": "No investigation was generated."
        }

    # Step 1: Verify cited log IDs
    reference_check = verify_log_references(
        investigation=state.investigation,
        relevant_logs=state.relevant_logs,
        context_logs=state.context_logs
    )


    if not reference_check["has_citations"]:
        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": (
                "The investigation contains no explicit log citations."
            ),
            "unsupported_claims": [
                "Investigation has no supporting log references."
            ],
            "missing_evidence": [
                "At least one valid log ID citation is required."
            ]
        }


    if not reference_check["valid"]:
        unsupported_ids = reference_check["unsupported_ids"]

        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": (
                "The investigation references log IDs "
                f"not found in the retrieved evidence: {unsupported_ids}"
            ),
            "unsupported_claims": [
                f"Unsupported log ID: {log_id}"
                for log_id in unsupported_ids
            ],
            "missing_evidence": [
                f"Log ID {log_id}"
                for log_id in unsupported_ids
            ]
        }

    
    # Step 2: Verify timestamps associated with log IDs
    timestamp_check = verify_log_timestamps(
        investigation=state.investigation,
        relevant_logs=state.relevant_logs,
        context_logs=state.context_logs
    )

    if not timestamp_check["valid"]:
        mismatches = timestamp_check["mismatches"]

        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": (
                "The investigation contains timestamps "
                "that do not match the retrieved log evidence."
            ),
            "unsupported_claims": [
                (
                    f"Log ID {item['log_id']} has an incorrect "
                    f"timestamp: {item['claimed_timestamp']}. "
                    f"Actual timestamp: {item['actual_timestamp']}."
                )
                for item in mismatches
            ],
            "missing_evidence": [
                (
                    f"Use the actual timestamp "
                    f"{item['actual_timestamp']} "
                    f"for Log ID {item['log_id']}."
                )
                for item in mismatches
            ]
        }


    # Step 3: Verify components associated with log IDs
    component_check = verify_log_components(
        investigation=state.investigation,
        relevant_logs=state.relevant_logs,
        context_logs=state.context_logs
    )

    if not component_check["valid"]:
        mismatches = component_check["mismatches"]

        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": (
                "The investigation contains components "
                "that do not match the retrieved log evidence."
            ),
            "unsupported_claims": [
                (
                    f"Log ID {item['log_id']} has an incorrect "
                    f"component: {item['claimed_component']}. "
                    f"Actual component: {item['actual_component']}."
                )
                for item in mismatches
            ],
            "missing_evidence": [
                (
                    f"Use the actual component "
                    f"{item['actual_component']} "
                    f"for Log ID {item['log_id']}."
                )
                for item in mismatches
            ]
        }



    # Step 4: Verify timeline coverage
    coverage_check = verify_timeline_coverage(
        investigation=state.investigation,
        timestamp_result=timestamp_check,
        component_result=component_check
    )

    if not coverage_check["valid"]:
        missing_timestamps = coverage_check["missing_timestamps"]
        missing_components = coverage_check["missing_components"]

        issues = []

        for log_id in missing_timestamps:
            issues.append(
                f"Log ID {log_id} has no verified timestamp."
            )

        for log_id in missing_components:
            issues.append(
                f"Log ID {log_id} has no verified component."
            )

        if not coverage_check["timeline_ids"]:
            issues.append(
                "The Incident Timeline is missing or contains no log IDs."
            )

        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": coverage_check["reason"],
            "unsupported_claims": issues,
            "missing_evidence": issues
        }

        # Step 5: Verify timeline event messages
    message_check = verify_log_messages(
        investigation=state.investigation,
        relevant_logs=state.relevant_logs,
        context_logs=state.context_logs
    )

    if not message_check["valid"]:
        issues = []

        for mismatch in message_check["mismatches"]:
            issues.append(
                f"Log ID {mismatch['log_id']} has an incorrect "
                f"event message: {mismatch['claimed_message']}. "
                f"Actual message: {mismatch['actual_message']}."
            )

        for item in message_check["unverified"]:
            issues.append(
                f"Log ID {item['log_id']} could not be verified: "
                f"{item['reason']}."
            )

        for log_id in message_check["missing_messages"]:
            if not any(
                f"Log ID {log_id} " in issue
                for issue in issues
            ):
                issues.append(
                    f"Log ID {log_id} has no verified event message."
                )

        return {
            "is_grounded": False,
            "grounding_verdict": "not_grounded",
            "verification_reason": message_check["reason"],
            "unsupported_claims": issues,
            "missing_evidence": issues
        }

    # Step 6: Verify claims with Gemini
    grade = grade_grounding(
        question=state.question,
        investigation=state.investigation,
        relevant_logs=state.relevant_logs,
        context_logs=state.context_logs
    )

    return {
        "is_grounded": grade.verdict == "grounded",
        "grounding_verdict": grade.verdict,
        "verification_reason": grade.reason,
        "unsupported_claims": grade.unsupported_claims,
        "missing_evidence": grade.missing_evidence
    }



def insufficient_evidence(state: IncidentState) -> dict:
    """
    Handle investigations with no relevant evidence.
    """

    message = (
        "Insufficient evidence to investigate the incident.\n\n"
        f"Question: {state.question}\n"
        f"Dataset: {state.dataset or 'All datasets'}\n\n"
        "No relevant logs were found to support an investigation."
    )

    return {
        "investigation": message,
        "final_report": message,
        "is_grounded": None,
        "grounding_verdict": None,
        "verification_reason": (
            "Grounding verification was skipped because "
            "no relevant evidence was retrieved."
        )
    }


def revise_investigation(state: IncidentState) -> dict:
    """
    Revise an investigation using grounding feedback.
    """

    load_dotenv()

    if not state.investigation:
        return {
            "revision_count": state.revision_count + 1
        }

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        max_retries=2
    )

    chain = revision_prompt() | llm

    response = invoke_with_retry(chain, {
        "question": state.question,
        "investigation": state.investigation,
        "verification_reason": state.verification_reason or "",
        "unsupported_claims": state.unsupported_claims,
        "missing_evidence": state.missing_evidence,
        "relevant_logs": state.relevant_logs,
        "context_logs": state.context_logs
    })

    if isinstance(response.content, str):
        revised_text = response.content
    else:
        revised_text = "\n".join(
            block["text"]
            for block in response.content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return {
        "investigation": revised_text,
        "revision_count": state.revision_count + 1,
        "is_grounded": None,
        "grounding_verdict": None,
        "verification_reason": None,
        "unsupported_claims": [],
        "missing_evidence": []
    }



def generate_final_report(state: IncidentState) -> dict:
    """
    Prepare the final report from a grounded investigation.
    """

    if state.grounding_verdict != "grounded":
        return {
            "final_report": (
                "Investigation could not be verified "
                "against the retrieved log evidence."
            )
        }

    return {
        "final_report": state.investigation
    }


def reject_investigation(state: IncidentState) -> dict:
    """
    Handle investigations that failed grounding verification.
    """

    return {
        "final_report": (
            "Incident investigation could not be verified "
            "against the retrieved log evidence.\n\n"
            f"Verification result: {state.grounding_verdict}\n"
            f"Revisions attempted: {state.revision_count}\n"
            f"Reason: {state.verification_reason}\n\n"
            "The investigation was not accepted because "
            "some claims could not be supported by the logs."
        )
    }

