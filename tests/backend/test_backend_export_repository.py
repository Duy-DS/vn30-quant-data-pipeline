import json
import shutil
from pathlib import Path

from backend.app.repositories.export_repository import ExportRepository, ExportResourceNotFoundError
from backend.app.services.covariance_service import CovarianceService
from backend.app.services.metadata_service import MetadataService
from backend.app.services.overview_service import OverviewService
from backend.app.services.ticker_service import TickerService


TMP_EXPORT_ROOT = Path(".pytest_tmp_backend_export")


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


def test_export_repository_reads_fixture_files():
    export_root = _build_export_fixture()
    repository = ExportRepository(str(export_root))

    metadata = repository.get_metadata()
    overview = repository.get_overview()
    tickers = repository.list_tickers()
    ticker_detail = repository.get_ticker_detail("aaa")

    assert metadata["latest_data_date"] == "2024-01-03"
    assert overview["latest_snapshot"]["ticker_count"] == 1
    assert tickers[0]["ticker"] == "AAA"
    assert ticker_detail["ticker"] == "AAA"

    shutil.rmtree(export_root)


def test_services_return_expected_shapes_and_filters():
    export_root = _build_export_fixture()
    repository = ExportRepository(str(export_root))

    metadata_service = MetadataService(repository)
    overview_service = OverviewService(repository)
    ticker_service = TickerService(repository)
    covariance_service = CovarianceService(repository)

    health = metadata_service.get_health()
    overview = overview_service.get_overview()
    tickers = ticker_service.list_tickers()
    ticker_detail = ticker_service.get_ticker_detail("BBB")
    covariance = covariance_service.get_covariance(["BBB"])

    assert health["status"] == "ok"
    assert overview["latest_snapshot"]["time"] == "2024-01-03"
    assert len(tickers) == 2
    assert ticker_detail["ticker"] == "BBB"
    assert covariance == {"tickers": ["BBB"], "matrix": [[0.2]]}

    shutil.rmtree(export_root)


def test_repository_raises_for_unknown_ticker():
    export_root = _build_export_fixture()
    repository = ExportRepository(str(export_root))

    try:
        repository.get_ticker_detail("ZZZ")
        raise AssertionError("Expected unknown ticker lookup to fail.")
    except ExportResourceNotFoundError:
        pass
    finally:
        shutil.rmtree(export_root)
