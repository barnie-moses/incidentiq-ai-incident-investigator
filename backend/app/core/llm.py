
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.app.core.config import settings


def create_llm() -> ChatGoogleGenerativeAI:
    """
    Create a Google Gemini LLM using centralized settings.
    """

    return ChatGoogleGenerativeAI(
        model=settings.LLM_MODEL,
        max_retries=settings.LLM_MAX_RETRIES,
    )
