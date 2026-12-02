
import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    """
    Centralized application configuration.
    """

    def __init__(self):
        # Database configuration
        self.DATABASE_URL = os.environ["DATABASE_URL"]

        # Google AI configuration
        self.GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]

        # LLM configuration
        self.LLM_MODEL = os.getenv(
            "LLM_MODEL",
            "gemini-3.5-flash-lite",
        )

        self.LLM_MAX_RETRIES = int(
            os.getenv("LLM_MAX_RETRIES", "2")
        )

        self.CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
        ]


settings = Settings()
