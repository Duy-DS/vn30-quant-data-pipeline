from fastapi import APIRouter, HTTPException

from backend.app.repositories.export_repository import ExportDataNotReadyError, ExportResourceNotFoundError
from backend.app.schemas.ticker import TickerDetailResponse, TickerListItem
from backend.app.services.ticker_service import TickerService

router = APIRouter(prefix="/api/v1", tags=["tickers"])
service = TickerService()


@router.get("/tickers", response_model=list[TickerListItem])
def list_tickers() -> list[TickerListItem]:
    try:
        return [TickerListItem.model_validate(item) for item in service.list_tickers()]
    except ExportDataNotReadyError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.get("/tickers/{ticker}", response_model=TickerDetailResponse)
def get_ticker_detail(ticker: str) -> TickerDetailResponse:
    try:
        return TickerDetailResponse.model_validate(service.get_ticker_detail(ticker))
    except ExportResourceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ExportDataNotReadyError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
