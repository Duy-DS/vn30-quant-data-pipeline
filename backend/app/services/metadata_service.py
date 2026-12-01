from typing import Any, Optional

from backend.app.repositories.export_repository import ExportRepository


class MetadataService:
    def __init__(self, repository: Optional[ExportRepository] = None):
        self.repository = repository or ExportRepository()

    def get_metadata(self) -> dict[str, Any]:
        return self.repository.get_metadata()

    def get_health(self) -> dict[str, Any]:
        metadata = self.get_metadata()
        available_tickers = metadata.get("available_tickers")
        if not isinstance(available_tickers, list):
            available_tickers = []

        return {
            "status": "ok",
            "latest_data_date": metadata.get("latest_data_date"),
            "generated_at": metadata.get("generated_at"),
            "available_tickers": available_tickers,
        }
