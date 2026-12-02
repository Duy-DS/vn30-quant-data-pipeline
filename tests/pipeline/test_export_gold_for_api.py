import json
import shutil
from datetime import date
from pathlib import Path

import pandas as pd

from src.serving.export_gold_for_api import build_api_payloads, export_gold_for_api


class _FakeFrame:
    def __init__(self, dataframe):
        self._dataframe = dataframe

    def toPandas(self):
        return self._dataframe.copy()


class _FakeReader:
    def __init__(self, datasets):
        self._datasets = datasets
        self._options = {}

    def option(self, key, value):
        self._options[key] = value
        return self

    def parquet(self, path):
        return _FakeFrame(self._datasets[path])

    def csv(self, path):
        return _FakeFrame(self._datasets[path])


class _FakeSpark:
    def __init__(self, datasets):
        self.read = _FakeReader(datasets)


def _row_ret(d, t, o, h, l_val, c, v, r):
    return {
        "time": d,
        "ticker": t,
        "open": o,
        "high": h,
        "low": l_val,
        "close": c,
        "volume": v,
        "daily_return": r,
    }


def _row_mon(t, y, m, avg_c, vol_r, avg_r, tot_v):
    return {
        "ticker": t,
        "year": y,
        "month": m,
        "avg_close_price": avg_c,
        "monthly_volatility_range": vol_r,
        "avg_daily_return": avg_r,
        "total_volume": tot_v,
    }


def _row_mkt(d, avg_c, tot_v, avg_r, cnt):
    return {
        "time": d,
        "avg_close_price": avg_c,
        "total_volume": tot_v,
        "avg_daily_return": avg_r,
        "ticker_count": cnt,
    }


def test_build_api_payloads_creates_backend_serving_contract():
    df_returns = pd.DataFrame(
        [
            _row_ret(date(2024, 1, 2), "AAA", 10.0, 11.0, 9.0, 10.0, 100, 0.1),
            _row_ret(date(2024, 1, 3), "AAA", 11.0, 12.0, 10.0, 11.0, 110, 0.05),
            _row_ret(date(2024, 1, 2), "BBB", 20.0, 22.0, 19.0, 20.0, 200, -0.1),
        ]
    )
    df_ticker_monthly_summary = pd.DataFrame(
        [
            _row_mon("AAA", 2024, 1, 10.5, 3.0, 0.075, 210),
            _row_mon("BBB", 2024, 1, 20.0, 3.0, -0.1, 200),
        ]
    )
    df_market_daily_summary = pd.DataFrame(
        [
            _row_mkt(date(2024, 1, 2), 15.0, 300, 0.0, 2),
            _row_mkt(date(2024, 1, 3), 11.0, 110, 0.05, 1),
        ]
    )
    df_covariance = pd.DataFrame(
        [
            {"ticker": "AAA", "AAA": 0.1, "BBB": 0.01},
            {"ticker": "BBB", "AAA": 0.01, "BBB": 0.2},
        ]
    )

    payloads = build_api_payloads(
        df_returns=df_returns,
        df_ticker_monthly_summary=df_ticker_monthly_summary,
        df_market_daily_summary=df_market_daily_summary,
        df_covariance=df_covariance,
        source_gold_root="hdfs://namenode:9000/stock-portfolio/gold",
        generated_at="2026-03-14T00:00:00Z",
    )

    assert payloads["metadata"]["available_tickers"] == ["AAA", "BBB"]
    assert payloads["metadata"]["latest_data_date"] == "2024-01-03"
    assert payloads["overview"]["latest_snapshot"]["time"] == "2024-01-03"
    assert payloads["ticker_list"][0]["ticker"] == "AAA"
    assert payloads["ticker_details"]["AAA"]["monthly_summary"][0]["avg_close_price"] == 10.5
    assert payloads["covariance"]["tickers"] == ["AAA", "BBB"]
    assert payloads["covariance"]["matrix"][1][1] == 0.2


def test_export_gold_for_api_writes_expected_json_files():
    tmp_root = Path(".pytest_tmp_api_export")
    if tmp_root.exists():
        shutil.rmtree(tmp_root)

    gold_root = tmp_root / "gold"
    export_root = tmp_root / "api"

    returns_path = str(gold_root / "vn30_daily_returns")
    monthly_path = str(gold_root / "vn30_ticker_monthly_summary")
    market_path = str(gold_root / "vn30_market_daily_summary")
    covariance_path = str(gold_root / "vn30_covariance_matrix")

    fake_spark = _FakeSpark(
        {
            returns_path: pd.DataFrame(
                [
                    _row_ret(date(2024, 1, 2), "AAA", 10.0, 11.0, 9.0, 10.0, 100, 0.1),
                    _row_ret(date(2024, 1, 3), "AAA", 11.0, 12.0, 10.0, 11.0, 110, 0.05),
                    _row_ret(date(2024, 1, 2), "BBB", 20.0, 22.0, 19.0, 20.0, 200, -0.1),
                ]
            ),
            monthly_path: pd.DataFrame(
                [
                    _row_mon("AAA", 2024, 1, 10.5, 3.0, 0.075, 210),
                    _row_mon("BBB", 2024, 1, 20.0, 3.0, -0.1, 200),
                ]
            ),
            market_path: pd.DataFrame(
                [
                    _row_mkt(date(2024, 1, 2), 15.0, 300, 0.0, 2),
                    _row_mkt(date(2024, 1, 3), 11.0, 110, 0.05, 1),
                ]
            ),
            covariance_path: pd.DataFrame(
                [
                    {"ticker": "AAA", "AAA": 0.1, "BBB": 0.01},
                    {"ticker": "BBB", "AAA": 0.01, "BBB": 0.2},
                ]
            ),
        }
    )

    output_paths = export_gold_for_api(gold_root=str(gold_root), export_root=str(export_root), spark=fake_spark)

    metadata = json.loads((export_root / "metadata.json").read_text(encoding="utf-8"))
    overview = json.loads((export_root / "overview" / "market_daily_summary.json").read_text(encoding="utf-8"))
    ticker_list = json.loads((export_root / "tickers" / "list.json").read_text(encoding="utf-8"))
    ticker_detail = json.loads((export_root / "tickers" / "AAA.json").read_text(encoding="utf-8"))

    assert output_paths["metadata"].endswith("metadata.json")
    assert metadata["available_tickers"] == ["AAA", "BBB"]
    assert overview["latest_snapshot"]["time"] == "2024-01-03"
    assert ticker_list[0]["ticker"] == "AAA"
    assert ticker_detail["daily_returns"][0]["ticker"] == "AAA"

    shutil.rmtree(tmp_root)


def test_export_gold_for_api_prunes_stale_ticker_json_files_on_rerun():
    tmp_root = Path(".pytest_tmp_api_export_prune")
    if tmp_root.exists():
        shutil.rmtree(tmp_root)

    gold_root = tmp_root / "gold"
    export_root = tmp_root / "api"

    returns_path = str(gold_root / "vn30_daily_returns")
    monthly_path = str(gold_root / "vn30_ticker_monthly_summary")
    market_path = str(gold_root / "vn30_market_daily_summary")
    covariance_path = str(gold_root / "vn30_covariance_matrix")

    first_spark = _FakeSpark(
        {
            returns_path: pd.DataFrame(
                [
                    _row_ret(date(2024, 1, 2), "AAA", 10.0, 11.0, 9.0, 10.0, 100, 0.1),
                    _row_ret(date(2024, 1, 2), "BBB", 20.0, 22.0, 19.0, 20.0, 200, -0.1),
                ]
            ),
            monthly_path: pd.DataFrame(
                [
                    _row_mon("AAA", 2024, 1, 10.5, 3.0, 0.075, 210),
                    _row_mon("BBB", 2024, 1, 20.0, 3.0, -0.1, 200),
                ]
            ),
            market_path: pd.DataFrame(
                [_row_mkt(date(2024, 1, 2), 15.0, 300, 0.0, 2)]
            ),
            covariance_path: pd.DataFrame(
                [
                    {"ticker": "AAA", "AAA": 0.1, "BBB": 0.01},
                    {"ticker": "BBB", "AAA": 0.01, "BBB": 0.2},
                ]
            ),
        }
    )

    export_gold_for_api(gold_root=str(gold_root), export_root=str(export_root), spark=first_spark)
    assert (export_root / "tickers" / "BBB.json").exists()

    second_spark = _FakeSpark(
        {
            returns_path: pd.DataFrame(
                [_row_ret(date(2024, 1, 3), "AAA", 11.0, 12.0, 10.0, 11.0, 110, 0.05)]
            ),
            monthly_path: pd.DataFrame(
                [_row_mon("AAA", 2024, 1, 11.0, 2.0, 0.05, 110)]
            ),
            market_path: pd.DataFrame(
                [_row_mkt(date(2024, 1, 3), 11.0, 110, 0.05, 1)]
            ),
            covariance_path: pd.DataFrame(
                [{"ticker": "AAA", "AAA": 0.1}]
            ),
        }
    )

    export_gold_for_api(gold_root=str(gold_root), export_root=str(export_root), spark=second_spark)

    ticker_list = json.loads((export_root / "tickers" / "list.json").read_text(encoding="utf-8"))

    assert [item["ticker"] for item in ticker_list] == ["AAA"]
    assert (export_root / "tickers" / "AAA.json").exists()
    assert not (export_root / "tickers" / "BBB.json").exists()

    shutil.rmtree(tmp_root)
