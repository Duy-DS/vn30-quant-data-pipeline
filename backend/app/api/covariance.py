from fastapi import APIRouter, HTTPException, Query

from backend.app.repositories.export_repository import ExportDataNotReadyError, ExportResourceNotFoundError
from backend.app.schemas.covariance import CovarianceResponse
from backend.app.services.covariance_service import CovarianceService

router = APIRouter(prefix="/api/v1", tags=["covariance"])
service = CovarianceService()


@router.get("/covariance", response_model=CovarianceResponse)
def get_covariance(
    tickers: str | None = Query(default=None, description="Comma-separated ticker list"),
) -> CovarianceResponse:
    requested_tickers = [value for value in (tickers or "").split(",") if value.strip()]
    try:
        return CovarianceResponse.model_validate(service.get_covariance(requested_tickers or None))
    except ExportResourceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ExportDataNotReadyError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
