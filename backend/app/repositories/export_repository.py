import json
from pathlib import Path
from typing import Any, Optional

from backend.app.core.config import get_export_root


class ExportDataNotReadyError(FileNotFoundError):
    pass


class ExportResourceNotFoundError(FileNotFoundError):
    pass


class ExportRepository:
    def __init__(self, export_root: Optional[str] = None):
        self.export_root = self._resolve_export_root(export_root)

    @staticmethod
    def _resolve_export_root(export_root: Optional[str]) -> Path:
        if export_root is None:
            return get_export_root()

        normalized = export_root.strip()
        if "://" in normalized:
            raise ValueError("Backend API chỉ hỗ trợ đường dẫn local cho dữ liệu export.")

        return Path(normalized).resolve()

    def _load_json(self, path: Path, missing_error: type[FileNotFoundError]) -> Any:
        if not path.exists():
            raise missing_error(f"Export file not found: {path}")

        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ExportDataNotReadyError(f"Export file is not valid JSON: {path}") from error

    def _metadata_path(self) -> Path:
        return self.export_root / "metadata.json"

    def _overview_path(self) -> Path:
        return self.export_root / "overview" / "market_daily_summary.json"

    def get_metadata(self) -> dict[str, Any]:
        return self._load_json(self._metadata_path(), ExportDataNotReadyError)

    def get_overview(self) -> dict[str, Any]:
        return self._load_json(self._overview_path(), ExportDataNotReadyError)

    def list_tickers(self) -> list[dict[str, Any]]:
        data = self._load_json(self.export_root / "tickers" / "list.json", ExportDataNotReadyError)
        return list(data)

    def get_ticker_detail(self, ticker: str) -> dict[str, Any]:
        normalized_ticker = ticker.strip().upper()
        if not normalized_ticker:
            raise ExportResourceNotFoundError("Ticker is required.")
        path = self.export_root / "tickers" / f"{normalized_ticker}.json"
        return self._load_json(path, ExportResourceNotFoundError)

    def get_covariance(self) -> dict[str, Any]:
        return self._load_json(self.export_root / "covariance" / "matrix.json", ExportDataNotReadyError)

    def get_portfolio_markowitz(self) -> dict[str, Any]:
        return self._load_json(self.export_root / "portfolio" / "markowitz.json", ExportDataNotReadyError)
