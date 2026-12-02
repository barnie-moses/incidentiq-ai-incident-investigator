"""Read-only architecture documentation. No database or model calls."""
from fastapi import APIRouter, Response

from backend.app.content.architecture import ARCHITECTURE
from backend.app.schemas.architecture import ArchitectureResponse
from backend.app.services.architecture_service import render_workflow_svg

router = APIRouter(prefix="/architecture", tags=["Architecture"])


@router.get("/decisions", response_model=ArchitectureResponse)
def get_architecture() -> ArchitectureResponse:
    """Return reviewed decision sections, stack, attribution, and workflow."""
    return ARCHITECTURE


@router.get(
    "/workflow.svg",
    response_class=Response,
    responses={200: {"content": {"image/svg+xml": {}}}},
)
def get_workflow_image() -> Response:
    """Serve an accessible SVG generated from the JSON workflow nodes and edges."""
    return Response(
        content=render_workflow_svg(ARCHITECTURE.workflow),
        media_type="image/svg+xml",
        headers={"X-Content-Type-Options": "nosniff"},
    )
