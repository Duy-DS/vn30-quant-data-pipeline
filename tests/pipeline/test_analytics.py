from datetime import date

import pytest

from src.gold.analytics import calculate_features


def test_calculate_features_builds_ticker_and_market_summaries(spark):
    df_silver = spark.createDataFrame(
        [
            (date(2024, 1, 1), "AAA", 10.0, 11.0, 9.0, 10.0, 100),
            (date(2024, 1, 2), "AAA", 12.0, 13.0, 11.0, 12.0, 110),
            (date(2024, 1, 3), "AAA", 12.0, 14.0, 10.0, 12.0, 120),
            (date(2024, 1, 1), "BBB", 20.0, 21.0, 19.0, 20.0, 200),
            (date(2024, 1, 2), "BBB", 18.0, 19.0, 17.0, 18.0, 210),
            (date(2024, 1, 3), "BBB", 21.0, 22.0, 20.0, 21.0, 220),
        ],
        ["time", "ticker", "open", "high", "low", "close", "volume"],
    )

    df_returns, df_ticker_monthly_summary, df_market_daily_summary = calculate_features(df_silver)

    returns = {(row["ticker"], row["time"]): row["daily_return"] for row in df_returns.collect()}
    assert returns[("AAA", date(2024, 1, 2))] == 0.2
    assert returns[("BBB", date(2024, 1, 2))] == -0.1

    monthly_summary = {row["ticker"]: row.asDict() for row in df_ticker_monthly_summary.collect()}
    assert monthly_summary["AAA"]["avg_close_price"] == 12.0
    assert monthly_summary["AAA"]["monthly_volatility_range"] == 4.0
    assert monthly_summary["AAA"]["total_volume"] == 230
    assert monthly_summary["BBB"]["avg_close_price"] == 19.5
    assert monthly_summary["BBB"]["avg_daily_return"] == pytest.approx(0.0333, abs=1e-4)

    market_summary = {row["time"]: row.asDict() for row in df_market_daily_summary.collect()}
    assert market_summary[date(2024, 1, 2)]["avg_close_price"] == 15.0
    assert market_summary[date(2024, 1, 2)]["total_volume"] == 320
    assert market_summary[date(2024, 1, 2)]["avg_daily_return"] == 0.05
    assert market_summary[date(2024, 1, 2)]["ticker_count"] == 2
