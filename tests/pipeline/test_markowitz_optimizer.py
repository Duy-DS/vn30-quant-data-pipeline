from datetime import date, timedelta
import math

import numpy as np
import pandas as pd

from src.gold.markowitz_optimizer import optimize_markowitz_portfolio


def _make_synthetic_gold(n_days: int = 120):
    rng = np.random.default_rng(42)
    tickers = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
    means = np.array([0.0012, 0.0009, 0.0007, 0.0005, 0.0003, 0.0008])
    vols = np.array([0.015, 0.018, 0.012, 0.010, 0.022, 0.016])

    start_dt = date(2024, 1, 2)
    rows = []
    returns_mat = np.zeros((n_days, len(tickers)))
    for t_idx in range(n_days):
        common = rng.normal(0.0, 0.005)
        for a_idx, ticker in enumerate(tickers):
            r = float(means[a_idx] + 0.5 * common + rng.normal(0.0, vols[a_idx]))
            returns_mat[t_idx, a_idx] = r
            rows.append(
                {
                    "time": start_dt + timedelta(days=t_idx),
                    "ticker": ticker,
                    "daily_return": round(r, 4),
                }
            )

    df_returns = pd.DataFrame(rows)
    cov_mat = np.cov(returns_mat, rowvar=False)
    cov_rows = []
    for i, ticker in enumerate(tickers):
        row = {"ticker": ticker}
        for j, col_ticker in enumerate(tickers):
            row[col_ticker] = float(cov_mat[i, j])
        cov_rows.append(row)
    df_covariance = pd.DataFrame(cov_rows)
    return df_returns, df_covariance


def test_markowitz_optimizer_respects_constraints_and_frontier():
    df_returns, df_covariance = _make_synthetic_gold()
    result = optimize_markowitz_portfolio(
        df_returns=df_returns,
        df_covariance=df_covariance,
        risk_free_rate=0.045,
        max_weight=0.25,
        frontier_points=26,
        generated_at="2026-12-01T00:00:00Z",
    )

    assert result["ticker_count"] == 6
    assert len(result["clusters"]) >= 2
    assert len(result["assets"]) == 6
    assert 2 <= len(result["efficient_frontier"]) <= 26
    assert len(result["backtest_series"]) == 120

    strategies = result["strategies"]
    assert set(strategies.keys()) == {"max_sharpe", "min_volatility", "equal_weight"}

    for strat_key, strat in strategies.items():
        weights = [item["weight"] for item in strat["allocations"]]
        assert math.isclose(sum(weights), 1.0, rel_tol=1e-4, abs_tol=1e-4), strat_key
        assert all(0.0 <= w <= 0.25 + 1e-4 for w in weights), strat_key
        assert math.isfinite(strat["expected_return"])
        assert math.isfinite(strat["volatility"])
        assert math.isfinite(strat["sharpe_ratio"])

    assert strategies["max_sharpe"]["sharpe_ratio"] >= strategies["min_volatility"]["sharpe_ratio"] - 1e-4
    assert strategies["max_sharpe"]["sharpe_ratio"] >= strategies["equal_weight"]["sharpe_ratio"] - 1e-4
    assert strategies["min_volatility"]["volatility"] <= strategies["equal_weight"]["volatility"] + 1e-4

