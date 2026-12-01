import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import main as backend_main
from backend.app.api import covariance as covariance_api
from backend.app.api import health as health_api
from backend.app.api import overview as overview_api
from backend.app.api import ticker as ticker_api
from backend.app.repositories.export_repository import ExportRepository
from backend.app.services.covariance_service import CovarianceService
from backend.app.services.metadata_service import MetadataService
from backend.app.services.overview_service import OverviewService
from backend.app.services.ticker_service import TickerService


TMP_EXPORT_ROOT = Path(".pytest_tmp_backend_api")


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_export_fixture() -> Path:
    if TMP_EXPORT_ROOT.exists():
        shutil.rmtree(TMP_EXPORT_ROOT)

    _write_json(
        TMP_EXPORT_ROOT / "metadata.json",
        {
            "generated_at": "2026-03-14T00:00:00Z",
            "source_gold_root": "hdfs://namenode:9000/stock-portfolio/gold",
            "latest_data_date": "2024-01-03",
            "date_range": {"start": "2024-01-02", "end": "2024-01-03"},
            "available_tickers": ["AAA", "BBB"],
            "datasets": {
                "overview": "overview/market_daily_summary.json",
                "tickers": "tickers/list.json",
                "covariance": "covariance/matrix.json",
            },
            "totals": {
                "ticker_count": 2,
                "market_points": 2,
                "ticker_monthly_points": 2,
                "daily_return_points": 3,
            },
        },
    )
    _write_json(
        TMP_EXPORT_ROOT / "overview" / "market_daily_summary.json",
        {
            "latest_snapshot": {
                "time": "2024-01-03",
                "avg_close_price": 11.0,
                "total_volume": 110,
                "avg_daily_return": 0.05,
                "ticker_count": 1,
            },
            "series": [
                {
                    "time": "2024-01-02",
                    "avg_close_price": 15.0,
                    "total_volume": 300,
                    "avg_daily_return": 0.0,
                    "ticker_count": 2,
                }
            ],
        },
    )
    _write_json(
        TMP_EXPORT_ROOT / "tickers" / "list.json",
        [
            {
                "ticker": "AAA",
                "latest_month": "2024-01",
                "date_range": {"start": "2024-01-02", "end": "2024-01-03"},
                "points": {"monthly_summary": 1, "daily_returns": 2},
            },
            {
                "ticker": "BBB",
                "latest_month": "2024-01",
                "date_range": {"start": "2024-01-02", "end": "2024-01-02"},
                "points": {"monthly_summary": 1, "daily_returns": 1},
            },
        ],
    )
    _write_json(
        TMP_EXPORT_ROOT / "tickers" / "AAA.json",
        {
            "ticker": "AAA",
            "date_range": {"start": "2024-01-02", "end": "2024-01-03"},
            "monthly_summary": [
                {
                    "ticker": "AAA",
                    "year": 2024,
                    "month": 1,
                    "avg_close_price": 10.5,
                    "monthly_volatility_range": 3.0,
                    "avg_daily_return": 0.075,
                    "total_volume": 210,
                }
            ],
            "daily_returns": [
                {
                    "time": "2024-01-02",
                    "ticker": "AAA",
                    "open": 10.0,
                    "high": 11.0,
                    "low": 9.0,
                    "close": 10.0,
                    "volume": 100,
                    "daily_return": 0.1,
                }
            ],
        },
    )
    _write_json(
        TMP_EXPORT_ROOT / "tickers" / "BBB.json",
        {
            "ticker": "BBB",
            "date_range": {"start": "2024-01-02", "end": "2024-01-02"},
            "monthly_summary": [],
            "daily_returns": [],
        },
    )
    _write_json(
        TMP_EXPORT_ROOT / "covariance" / "matrix.json",
        {"tickers": ["AAA", "BBB"], "matrix": [[0.1, 0.01], [0.01, 0.2]]},
    )
    return TMP_EXPORT_ROOT


def _patch_services(export_root: Path):
    repository = ExportRepository(str(export_root))
    health_api.service = MetadataService(repository)
    overview_api.service = OverviewService(repository)
    ticker_api.service = TickerService(repository)
    covariance_api.service = CovarianceService(repository)


def test_backend_api_serves_mvp_routes():
    export_root = _build_export_fixture()
    _patch_services(export_root)

    client = TestClient(backend_main.app)

    health_response = client.get("/health")
    meta_response = client.get("/api/v1/meta")
    overview_response = client.get("/api/v1/overview")
    tickers_response = client.get("/api/v1/tickers")
    ticker_response = client.get("/api/v1/tickers/AAA")
    covariance_response = client.get("/api/v1/covariance", params={"tickers": "BBB"})

    assert health_response.status_code == 200
    assert health_response.json()["latest_data_date"] == "2024-01-03"
    assert meta_response.status_code == 200
    assert meta_response.json()["available_tickers"] == ["AAA", "BBB"]
    assert overview_response.status_code == 200
    assert overview_response.json()["latest_snapshot"]["time"] == "2024-01-03"
    assert tickers_response.status_code == 200
    assert tickers_response.json()[0]["ticker"] == "AAA"
    assert ticker_response.status_code == 200
    assert ticker_response.json()["ticker"] == "AAA"
    assert covariance_response.status_code == 200
    assert covariance_response.json() == {"tickers": ["BBB"], "matrix": [[0.2]]}

    shutil.rmtree(export_root)
