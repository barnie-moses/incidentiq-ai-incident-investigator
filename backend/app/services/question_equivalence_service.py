
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from backend.app.core.llm import create_llm

class QuestionEquivalence(BaseModel):
    equivalent: bool = Field(
        description=(
            "True only when both questions request "
            "the same information about the same incident."
        )
    )

    reason: str = Field(
        description="Brief explanation of the decision."
    )


def validate_question_equivalence(
    new_question: str,
    cached_question: str,
) -> QuestionEquivalence:

    load_dotenv()

    llm = create_llm()

    structured_llm = llm.with_structured_output(
        QuestionEquivalence
    )

    prompt = """
    You are validating semantic cache reuse for a
    production incident investigation system.

    Determine whether the two questions request
    exactly the same information.

    Consider:
    - Requested task: cause, prevention, count,
      diagnosis, or explanation.
    - Incident or system being discussed.
    - Time period, components, and error types.
    - Whether the same investigation report
      would fully answer both questions.

    Important rules:
    - Related topics are not necessarily equivalent.
    - A cause question is not equivalent to a
      prevention question.
    - A cause question is not equivalent to a
      counting question.
    - Do not assume that different incidents
      are the same.
    - If uncertain, return equivalent=False.

    Cached question:
    {cached_question}

    New question:
    {new_question}
    """

    try:
        result = structured_llm.invoke(
            prompt.format(
                cached_question=cached_question,
                new_question=new_question,
            )
        )

        if not isinstance(result, QuestionEquivalence):
            return QuestionEquivalence(
                equivalent=False,
                reason="Invalid validator response.",
            )

        return result

    except Exception as error:
        return QuestionEquivalence(
            equivalent=False,
            reason=f"Validation failed: {error}",
        )
