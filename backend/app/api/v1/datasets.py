from fastapi import APIRouter

from backend.app.services.dataset_service import get_available_datasets


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)


@router.get("")
def list_datasets():
    """
    Return all available datasets from PostgreSQL.
    """

    datasets = get_available_datasets()

    return {
        "datasets": datasets
    }