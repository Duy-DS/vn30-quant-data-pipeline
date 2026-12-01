from fastapi import APIRouter, HTTPException

from backend.app.core.config import API_V1_PREFIX
from backend.app.repositories.export_repository import ExportDataNotReadyError
from backend.app.schemas.overview import OverviewResponse
from backend.app.services.overview_service import OverviewService

router = APIRouter(prefix=API_V1_PREFIX, tags=["overview"])
service = OverviewService()


def _raise_service_unavailable(error: ExportDataNotReadyError) -> None:
    raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("/overview", response_model=OverviewResponse)
def get_overview() -> OverviewResponse:
    try:
        return OverviewResponse.model_validate(service.get_overview())
    except ExportDataNotReadyError as error:
        _raise_service_unavailable(error)
