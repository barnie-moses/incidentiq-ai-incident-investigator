
from typing import Literal
import os
from backend.app.core.llm import create_llm
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from backend.app.utils.retry import invoke_with_retry


class RelevanceGrade(BaseModel):
    relevance: Literal[
        "relevant",
        "not_relevant",
        "uncertain"
    ] = Field(
        description="Relevance of the log to the question."
    )

    reason: str = Field(
        description="Brief explanation of the relevance decision."
    )


def relevance_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a production incident investigation assistant.

            Your task is to determine whether a retrieved log provides
            useful evidence related to the incident being investigated.

            Grading rules:

            1. Mark "relevant" if the log directly describes the
            incident, an observed failure, or a potentially related
            error.

            2. A log confirming that a failure occurred is relevant,
            even if it does not explain the underlying root cause.

            3. Mark "not_relevant" if the log is unrelated or only
            describes normal operations without useful evidence.

            4. Mark "uncertain" if the log might be related, but
            the available information is insufficient to determine
            its relationship to the incident.

            5. Do not require a log to explain the root cause
            before marking it relevant.

            6. Do not assume that two events are causally connected
            without supporting evidence.

            7. Matching keywords alone does not establish relevance.

            Return a relevance grade and a short factual reason.

            """
        ),
        (
            "human",
            """
            Question:
            {question}

            Retrieved log:
            {document}

            Grade the relevance of this log.
            """
        )
    ])


def grade_document(
    question: str,
    document: str
) -> RelevanceGrade:
    """Grade a retrieved log using Google Gemini."""

    load_dotenv()

    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is missing from .env")

    llm = create_llm()

    structured_llm = llm.with_structured_output(
        RelevanceGrade,
        method="json_schema"
    )

    chain = relevance_prompt() | structured_llm

    result = invoke_with_retry(chain, {
    "question": question,
    "document": document
})

    if not isinstance(result, RelevanceGrade):
        raise ValueError("Gemini returned an invalid relevance grade")

    return result

