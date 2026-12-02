from typing import Any, Optional

from backend.app.repositories.export_repository import ExportRepository


class TickerService:
    def __init__(self, repository: Optional[ExportRepository] = None):
        self.repository = repository or ExportRepository()

    def list_tickers(self) -> list[dict[str, Any]]:
        return self.repository.list_tickers()

    def get_ticker_detail(self, ticker: str) -> dict[str, Any]:
        return self.repository.get_ticker_detail(ticker)
