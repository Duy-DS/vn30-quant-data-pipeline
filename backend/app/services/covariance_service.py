from typing import Any, Optional

from backend.app.repositories.export_repository import ExportRepository, ExportResourceNotFoundError


class CovarianceService:
    def __init__(self, repository: Optional[ExportRepository] = None):
        self.repository = repository or ExportRepository()

    def get_covariance(self, tickers: Optional[list[str]] = None) -> dict[str, Any]:
        payload = self.repository.get_covariance()
        if not tickers:
            return payload

        available_tickers = payload.get("tickers", [])
        matrix = payload.get("matrix", [])
        normalized = []
        for ticker in tickers:
            value = ticker.strip().upper()
            if value and value not in normalized:
                normalized.append(value)

        indices = [available_tickers.index(ticker) for ticker in normalized if ticker in available_tickers]
        if not indices:
            raise ExportResourceNotFoundError("No requested tickers exist in the covariance export.")

        filtered_tickers = [available_tickers[index] for index in indices]
        filtered_matrix = [[matrix[row_index][column_index] for column_index in indices] for row_index in indices]
        return {"tickers": filtered_tickers, "matrix": filtered_matrix}
