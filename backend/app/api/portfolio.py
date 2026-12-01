from fastapi import APIRouter, HTTPException, Query

from backend.app.core.config import API_V1_PREFIX
from backend.app.repositories.export_repository import ExportDataNotReadyError
from backend.app.schemas.portfolio import MarkowitzOptimizationResponse, StrategyKey
from backend.app.services.portfolio_service import PortfolioService

router = APIRouter(prefix=API_V1_PREFIX, tags=["portfolio"])
service = PortfolioService()


@router.get("/portfolio/optimize", response_model=MarkowitzOptimizationResponse)
def get_portfolio_optimization(
    strategy: StrategyKey = Query(
        default="max_sharpe",
        description="Benchmark strategy to highlight: max_sharpe, min_volatility, or equal_weight",
    ),
) -> MarkowitzOptimizationResponse:
    try:
        return MarkowitzOptimizationResponse.model_validate(
            service.get_markowitz_optimization(strategy=strategy)
        )
    except ExportDataNotReadyError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

