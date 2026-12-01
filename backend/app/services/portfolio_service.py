from typing import Any, Optional

from backend.app.repositories.export_repository import ExportRepository
from backend.app.schemas.portfolio import StrategyKey


class PortfolioService:
    def __init__(self, repository: Optional[ExportRepository] = None):
        self.repository = repository or ExportRepository()

    def get_markowitz_optimization(self, strategy: StrategyKey = "max_sharpe") -> dict[str, Any]:
        payload = self.repository.get_portfolio_markowitz()
        strategies = payload.get("strategies", {})
        highlighted = strategies.get(strategy) or strategies.get("max_sharpe")
        return {
            **payload,
            "selected_strategy": strategy,
            "highlighted_strategy": highlighted,
        }

