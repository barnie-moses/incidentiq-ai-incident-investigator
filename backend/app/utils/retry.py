
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception
)

from langchain_google_genai.chat_models import GoogleAPIError


def is_retryable_error(error: BaseException) -> bool:
    """
    Retry temporary Gemini API failures.
    """

    if not isinstance(error, GoogleAPIError):
        return False

    message = str(error)

    return any(
        status in message
        for status in (
            "503",
            "UNAVAILABLE",
            "429",
            "RESOURCE_EXHAUSTED"
        )
    )


@retry(
    retry=retry_if_exception(is_retryable_error),
    stop=stop_after_attempt(4),
    wait=wait_exponential(
        multiplier=2,
        min=2,
        max=30
    ),
    reraise=True
)
def invoke_with_retry(chain, inputs):
    """
    Invoke a Gemini chain with retry handling.
    """

    return chain.invoke(inputs)
