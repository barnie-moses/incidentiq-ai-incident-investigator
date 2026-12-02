
from typing import Literal
from backend.app.core.llm import create_llm
from pydantic import BaseModel, Field
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.app.prompts.grounding import grounding_prompt
from backend.app.utils.retry import invoke_with_retry


class GroundingGrade(BaseModel):
    """
    Result of checking an investigation
    against its supporting log evidence.
    """

    verdict: Literal[
        "grounded",
        "partially_grounded",
        "not_grounded"
    ]

    reason: str

    unsupported_claims: list[str] = Field(
        default_factory=list
    )

    missing_evidence: list[str] = Field(
        default_factory=list
    )




def grade_grounding(
    question: str,
    investigation: str,
    relevant_logs: list[dict],
    context_logs: list[dict]
) -> GroundingGrade:
    """
    Verify whether an incident investigation
    is supported by retrieved log evidence.
    """

    load_dotenv()

    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is missing.")

    # Initialize Gemini with structured output
    llm = create_llm()

    structured_llm = llm.with_structured_output(
        GroundingGrade,
        method="json_schema"
    )

    # Create the verification chain
    chain = grounding_prompt() | structured_llm

    # Evaluate the investigation
    result = invoke_with_retry(chain, {
    "question": question,
    "investigation": investigation,
    "relevant_logs": relevant_logs,
    "context_logs": context_logs
    })

    if result is None:
        raise ValueError("Grounding grader returned no result.")

    return GroundingGrade.model_validate(result)
