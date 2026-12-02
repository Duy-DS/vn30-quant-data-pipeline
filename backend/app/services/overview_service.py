from typing import Any, Optional

from backend.app.repositories.export_repository import ExportRepository


class OverviewService:
    def __init__(self, repository: Optional[ExportRepository] = None):
        self.repository = repository or ExportRepository()

    def get_overview(self) -> dict[str, Any]:
        return self.repository.get_overview()
