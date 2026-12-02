import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import main as backend_main
from backend.app.api import portfolio as portfolio_api
from backend.app.repositories.export_repository import ExportRepository
from backend.app.services.portfolio_service import PortfolioService

TMP_PORTFOLIO_ROOT = Path(".pytest_tmp_portfolio_api")


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_portfolio_fixture() -> Path:
    if TMP_PORTFOLIO_ROOT.exists():
        shutil.rmtree(TMP_PORTFOLIO_ROOT)

    sample_alloc_max = [
        {
            "ticker": "AAA",
            "cluster_id": 1,
            "cluster_label": "Cụm 1",
            "weight": 0.6,
            "annual_return": 0.22,
            "annual_volatility": 0.18,
        },
        {
            "ticker": "BBB",
            "cluster_id": 2,
            "cluster_label": "Cụm 2",
            "weight": 0.4,
            "annual_return": 0.14,
            "annual_volatility": 0.15,
        },
    ]
    sample_alloc_min = [
        {
            "ticker": "BBB",
            "cluster_id": 2,
            "cluster_label": "Cụm 2",
            "weight": 0.65,
            "annual_return": 0.14,
            "annual_volatility": 0.15,
        },
        {
            "ticker": "AAA",
            "cluster_id": 1,
            "cluster_label": "Cụm 1",
            "weight": 0.35,
            "annual_return": 0.22,
            "annual_volatility": 0.18,
        },
    ]
    sample_alloc_eq = [
        {
            "ticker": "AAA",
            "cluster_id": 1,
            "cluster_label": "Cụm 1",
            "weight": 0.5,
            "annual_return": 0.22,
            "annual_volatility": 0.18,
        },
        {
            "ticker": "BBB",
            "cluster_id": 2,
            "cluster_label": "Cụm 2",
            "weight": 0.5,
            "annual_return": 0.14,
            "annual_volatility": 0.15,
        },
    ]

    _write_json(
        TMP_PORTFOLIO_ROOT / "portfolio" / "markowitz.json",
        {
            "generated_at": "2026-12-01T00:00:00Z",
            "risk_free_rate": 0.045,
            "max_weight_cap": 0.5,
            "trading_days_per_year": 252,
            "ticker_count": 2,
            "clusters": [
                {"cluster_id": 1, "cluster_label": "Cụm 1", "tickers": ["AAA"], "avg_correlation": 1.0},
                {"cluster_id": 2, "cluster_label": "Cụm 2", "tickers": ["BBB"], "avg_correlation": 1.0},
            ],
            "assets": [
                {
                    "ticker": "AAA",
                    "cluster_id": 1,
                    "cluster_label": "Cụm 1",
                    "annual_return": 0.22,
                    "annual_volatility": 0.18,
                },
                {
                    "ticker": "BBB",
                    "cluster_id": 2,
                    "cluster_label": "Cụm 2",
                    "annual_return": 0.14,
                    "annual_volatility": 0.15,
                },
            ],
            "strategies": {
                "max_sharpe": {
                    "strategy": "max_sharpe",
                    "label": "Max Sharpe Ratio",
                    "expected_return": 0.188,
                    "volatility": 0.142,
                    "sharpe_ratio": 1.007,
                    "active_positions": 2,
                    "allocations": sample_alloc_max,
                },
                "min_volatility": {
                    "strategy": "min_volatility",
                    "label": "Min Volatility",
                    "expected_return": 0.168,
                    "volatility": 0.132,
                    "sharpe_ratio": 0.9318,
                    "active_positions": 2,
                    "allocations": sample_alloc_min,
                },
                "equal_weight": {
                    "strategy": "equal_weight",
                    "label": "Equal Weight (VN30)",
                    "expected_return": 0.18,
                    "volatility": 0.138,
                    "sharpe_ratio": 0.9782,
                    "active_positions": 2,
                    "allocations": sample_alloc_eq,
                },
            },
            "efficient_frontier": [
                {"expected_return": 0.168, "volatility": 0.132, "sharpe_ratio": 0.9318},
                {"expected_return": 0.188, "volatility": 0.142, "sharpe_ratio": 1.007},
            ],
            "backtest_series": [
                {"time": "2024-01-02", "max_sharpe": 100.5, "min_volatility": 100.2, "equal_weight": 100.3},
                {"time": "2024-01-03", "max_sharpe": 101.2, "min_volatility": 100.6, "equal_weight": 100.8},
            ],
        },
    )
    return TMP_PORTFOLIO_ROOT


def test_portfolio_optimize_endpoint_returns_valid_strategies():
    export_root = _build_portfolio_fixture()
    original_service = portfolio_api.service
    portfolio_api.service = PortfolioService(ExportRepository(str(export_root)))
    client = TestClient(backend_main.app)

    try:
        res_default = client.get("/api/v1/portfolio/optimize")
        assert res_default.status_code == 200
        payload = res_default.json()
        assert payload["selected_strategy"] == "max_sharpe"
        assert payload["highlighted_strategy"]["strategy"] == "max_sharpe"
        assert len(payload["efficient_frontier"]) == 2
        assert len(payload["backtest_series"]) == 2

        res_min_vol = client.get("/api/v1/portfolio/optimize?strategy=min_volatility")
        assert res_min_vol.status_code == 200
        assert res_min_vol.json()["selected_strategy"] == "min_volatility"
        assert res_min_vol.json()["highlighted_strategy"]["strategy"] == "min_volatility"

        res_invalid = client.get("/api/v1/portfolio/optimize?strategy=invalid_strat")
        assert res_invalid.status_code == 422
    finally:
        portfolio_api.service = original_service
        shutil.rmtree(export_root, ignore_errors=True)


def test_portfolio_optimize_returns_503_when_export_missing():
    missing_root = TMP_PORTFOLIO_ROOT / "missing"
    original_service = portfolio_api.service
    portfolio_api.service = PortfolioService(ExportRepository(str(missing_root)))
    client = TestClient(backend_main.app)

    try:
        res = client.get("/api/v1/portfolio/optimize")
        assert res.status_code == 503
    finally:
        portfolio_api.service = original_service

