from backend.app.api.v1.configuration import router as configuration_router
from backend.app.api.v1.evidence import router as evidence_router

from backend.app.api.v1.architecture import router as architecture_router

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError

from backend.app.api.v1.investigations import (
    router as investigations_router,
)
from backend.app.api.v1.datasets import (
    router as datasets_router,
)
from backend.app.core.exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler,
)
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings


app = FastAPI(
    title="IncidentIQ API",
    description="AI-powered production incident investigation",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(
    investigations_router,
    prefix="/api/v1",
)

app.include_router(
    datasets_router,
    prefix="/api/v1",
)


app.include_router(architecture_router, prefix="/api/v1")
app.include_router(configuration_router, prefix="/api/v1")
app.include_router(evidence_router, prefix="/api/v1")


# Handle expected HTTP errors.
app.add_exception_handler(
    HTTPException,
    http_exception_handler,
)

# Handle request validation errors.
app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

# Handle unexpected application errors.
app.add_exception_handler(
    Exception,
    unexpected_exception_handler,
)


@app.get("/health")
def health_check():
    return {"status": "ok"}
