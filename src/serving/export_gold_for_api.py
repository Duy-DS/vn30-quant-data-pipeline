import argparse
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

from src.core.pipeline_config import get_default_gold_outputs, get_default_gold_root_uri, get_local_api_export_root
from src.core.spark_runtime import create_spark_session
from src.gold.markowitz_optimizer import optimize_markowitz_portfolio

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)


def _serialize_value(value: Any) -> Any:
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def _records_from_dataframe(dataframe: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in dataframe.to_dict(orient="records"):
        records.append({key: _serialize_value(value) for key, value in row.items()})
    return records


def _prune_stale_json_files(directory: Path, expected_names: set[str]) -> None:
    for json_file in directory.glob("*.json"):
        if json_file.name not in expected_names:
            json_file.unlink()


def build_api_payloads(
    df_returns: pd.DataFrame,
    df_ticker_monthly_summary: pd.DataFrame,
    df_market_daily_summary: pd.DataFrame,
    df_covariance: pd.DataFrame,
    source_gold_root: str,
    generated_at: Optional[str] = None,
) -> Dict[str, Any]:
    generated_at = generated_at or pd.Timestamp.utcnow().isoformat()

    returns_sorted = df_returns.sort_values(["ticker", "time"]).reset_index(drop=True)
    monthly_sorted = df_ticker_monthly_summary.sort_values(["ticker", "year", "month"]).reset_index(drop=True)
    market_sorted = df_market_daily_summary.sort_values(["time"]).reset_index(drop=True)

    if "ticker" not in df_covariance.columns:
        raise ValueError("Covariance export requires a 'ticker' column.")

    available_tickers = sorted(
        {
            *returns_sorted.get("ticker", pd.Series(dtype=str)).dropna().astype(str).tolist(),
            *monthly_sorted.get("ticker", pd.Series(dtype=str)).dropna().astype(str).tolist(),
        }
    )

    all_dates = []
    if "time" in returns_sorted.columns and not returns_sorted.empty:
        all_dates.extend(returns_sorted["time"].dropna().tolist())
    if "time" in market_sorted.columns and not market_sorted.empty:
        all_dates.extend(market_sorted["time"].dropna().tolist())

    date_range = {"start": None, "end": None}
    latest_data_date = None
    if all_dates:
        normalized_dates = sorted(_serialize_value(value) for value in all_dates)
        date_range = {"start": normalized_dates[0], "end": normalized_dates[-1]}
        latest_data_date = normalized_dates[-1]

    latest_snapshot = None
    if not market_sorted.empty:
        latest_snapshot = _records_from_dataframe(market_sorted.tail(1))[0]

    ticker_list: list[dict[str, Any]] = []
    ticker_details: Dict[str, Dict[str, Any]] = {}
    for ticker in available_tickers:
        ticker_monthly = monthly_sorted[monthly_sorted["ticker"] == ticker].copy()
        ticker_returns = returns_sorted[returns_sorted["ticker"] == ticker].copy()

        latest_month = None
        if not ticker_monthly.empty:
            last_month = ticker_monthly.iloc[-1]
            latest_month = f"{int(last_month['year']):04d}-{int(last_month['month']):02d}"

        ticker_dates = []
        if "time" in ticker_returns.columns and not ticker_returns.empty:
            ticker_dates = sorted(_serialize_value(value) for value in ticker_returns["time"].dropna().tolist())

        ticker_date_range = {"start": None, "end": None}
        if ticker_dates:
            ticker_date_range = {"start": ticker_dates[0], "end": ticker_dates[-1]}

        ticker_list.append(
            {
                "ticker": ticker,
                "latest_month": latest_month,
                "date_range": ticker_date_range,
                "points": {
                    "monthly_summary": int(len(ticker_monthly)),
                    "daily_returns": int(len(ticker_returns)),
                },
            }
        )

        ticker_details[ticker] = {
            "ticker": ticker,
            "date_range": ticker_date_range,
            "monthly_summary": _records_from_dataframe(ticker_monthly),
            "daily_returns": _records_from_dataframe(ticker_returns),
        }

    covariance_rows = df_covariance.copy()
    covariance_rows["ticker"] = covariance_rows["ticker"].astype(str)
    matrix_tickers = covariance_rows["ticker"].tolist()
    value_columns = [column for column in matrix_tickers if column in covariance_rows.columns]
    if not value_columns:
        value_columns = [column for column in covariance_rows.columns if column != "ticker"]

    covariance_matrix = [
        [_serialize_value(value) for value in row]
        for row in covariance_rows[value_columns].to_numpy().tolist()
    ]

    markowitz_payload = None
    if len(available_tickers) >= 2 and not returns_sorted.empty:
        markowitz_payload = optimize_markowitz_portfolio(
            df_returns=returns_sorted,
            df_covariance=covariance_rows,
            generated_at=generated_at,
        )

    datasets_index = {
        "overview": "overview/market_daily_summary.json",
        "tickers": "tickers/list.json",
        "covariance": "covariance/matrix.json",
    }
    if markowitz_payload is not None:
        datasets_index["portfolio"] = "portfolio/markowitz.json"

    payloads = {
        "metadata": {
            "generated_at": generated_at,
            "source_gold_root": source_gold_root,
            "latest_data_date": latest_data_date,
            "date_range": date_range,
            "available_tickers": available_tickers,
            "datasets": datasets_index,
            "totals": {
                "ticker_count": len(available_tickers),
                "market_points": int(len(market_sorted)),
                "ticker_monthly_points": int(len(monthly_sorted)),
                "daily_return_points": int(len(returns_sorted)),
            },
        },
        "overview": {
            "latest_snapshot": latest_snapshot,
            "series": _records_from_dataframe(market_sorted),
        },
        "ticker_list": ticker_list,
        "ticker_details": ticker_details,
        "covariance": {
            "tickers": value_columns,
            "matrix": covariance_matrix,
        },
        "portfolio": markowitz_payload,
    }
    return payloads


def _atomic_write_json(path: Path, data: Any) -> None:
    tmp_path = path.with_suffix(f"{path.suffix}.tmp")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


def write_api_payloads(export_root: str, payloads: Dict[str, Any]) -> Dict[str, str]:
    root = Path(export_root)
    overview_dir = root / "overview"
    tickers_dir = root / "tickers"
    covariance_dir = root / "covariance"
    portfolio_dir = root / "portfolio"

    for directory in [root, overview_dir, tickers_dir, covariance_dir, portfolio_dir]:
        directory.mkdir(parents=True, exist_ok=True)

    output_paths = {
        "metadata": str(root / "metadata.json"),
        "overview": str(overview_dir / "market_daily_summary.json"),
        "ticker_list": str(tickers_dir / "list.json"),
        "covariance": str(covariance_dir / "matrix.json"),
    }

    _prune_stale_json_files(overview_dir, {"market_daily_summary.json"})
    _prune_stale_json_files(covariance_dir, {"matrix.json"})
    _prune_stale_json_files(
        tickers_dir,
        {"list.json", *(f"{ticker}.json" for ticker in payloads["ticker_details"].keys())},
    )
    expected_portfolio = {"markowitz.json"} if payloads.get("portfolio") is not None else set()
    _prune_stale_json_files(portfolio_dir, expected_portfolio)

    _atomic_write_json(Path(output_paths["metadata"]), payloads["metadata"])
    _atomic_write_json(Path(output_paths["overview"]), payloads["overview"])
    _atomic_write_json(Path(output_paths["ticker_list"]), payloads["ticker_list"])
    _atomic_write_json(Path(output_paths["covariance"]), payloads["covariance"])

    if payloads.get("portfolio") is not None:
        portfolio_path = portfolio_dir / "markowitz.json"
        _atomic_write_json(portfolio_path, payloads["portfolio"])
        output_paths["portfolio"] = str(portfolio_path)

    for ticker, detail in payloads["ticker_details"].items():
        ticker_path = tickers_dir / f"{ticker}.json"
        _atomic_write_json(ticker_path, detail)
        output_paths[f"ticker:{ticker}"] = str(ticker_path)

    return output_paths


def export_gold_for_api(
    gold_root: Optional[str] = None,
    export_root: Optional[str] = None,
    spark=None,
) -> Dict[str, str]:
    gold_root = gold_root or get_default_gold_root_uri()
    export_root = export_root or get_local_api_export_root()
    input_paths = get_default_gold_outputs(gold_root)

    owns_spark = spark is None
    spark = spark or create_spark_session("VN30_Gold_Export_For_API")

    try:
        LOGGER.info("Reading API source datasets from %s", gold_root)
        df_returns = spark.read.parquet(input_paths["returns"]).toPandas()
        df_ticker_monthly_summary = spark.read.parquet(input_paths["ticker_monthly_summary"]).toPandas()
        df_market_daily_summary = spark.read.parquet(input_paths["market_daily_summary"]).toPandas()
        df_covariance = (
            spark.read.option("header", True)
            .option("inferSchema", True)
            .csv(input_paths["covariance_matrix"])
            .toPandas()
        )

        payloads = build_api_payloads(
            df_returns=df_returns,
            df_ticker_monthly_summary=df_ticker_monthly_summary,
            df_market_daily_summary=df_market_daily_summary,
            df_covariance=df_covariance,
            source_gold_root=gold_root,
        )
        LOGGER.info("Writing API export files to %s", export_root)
        return write_api_payloads(export_root, payloads)
    finally:
        if owns_spark:
            spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Gold datasets into API-friendly JSON files.")
    parser.add_argument("--gold-root", type=str, default=get_default_gold_root_uri())
    parser.add_argument("--export-root", type=str, default=get_local_api_export_root())
    args = parser.parse_args()

    export_gold_for_api(gold_root=args.gold_root, export_root=args.export_root)


if __name__ == "__main__":
    main()
