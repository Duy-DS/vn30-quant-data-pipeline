from fastapi import APIRouter, HTTPException

from backend.app.core.config import API_V1_PREFIX
from backend.app.repositories.export_repository import ExportDataNotReadyError
from backend.app.schemas.common import HealthResponse, MetadataResponse
from backend.app.services.metadata_service import MetadataService

router = APIRouter(tags=["health"])
service = MetadataService()


def _raise_service_unavailable(error: ExportDataNotReadyError) -> None:
    raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    try:
        return HealthResponse.model_validate(service.get_health())
    except ExportDataNotReadyError as error:
        _raise_service_unavailable(error)


@router.get(f"{API_V1_PREFIX}/meta", response_model=MetadataResponse)
def get_meta() -> MetadataResponse:
    try:
        return MetadataResponse.model_validate(service.get_metadata())
    except ExportDataNotReadyError as error:
        _raise_service_unavailable(error)
