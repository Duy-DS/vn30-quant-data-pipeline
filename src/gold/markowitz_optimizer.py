import argparse
import json
import logging
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform

from src.core.pipeline_config import get_local_api_export_root

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)

TRADING_DAYS_PER_YEAR = 252
DEFAULT_RISK_FREE_RATE = 0.045
DEFAULT_MAX_WEIGHT = 0.25
DEFAULT_FRONTIER_POINTS = 28


def _align_inputs(
    df_returns: pd.DataFrame,
    df_covariance: pd.DataFrame,
) -> Tuple[List[str], pd.DataFrame, np.ndarray]:
    if df_returns.empty:
        raise ValueError("Daily returns dataset is empty.")
    if "ticker" not in df_covariance.columns:
        raise ValueError("Covariance dataset requires a 'ticker' column.")

    pivot_returns = (
        df_returns.pivot_table(index="time", columns="ticker", values="daily_return", aggfunc="first")
        .sort_index()
        .fillna(0.0)
    )

    cov_df = df_covariance.copy()
    cov_df["ticker"] = cov_df["ticker"].astype(str)
    cov_tickers = cov_df["ticker"].tolist()
    tickers = [t for t in cov_tickers if t in pivot_returns.columns and t in cov_df.columns]
    if len(tickers) < 2:
        raise ValueError("At least 2 common tickers are required for Markowitz optimization.")

    pivot_returns = pivot_returns[tickers]
    cov_indexed = cov_df.set_index("ticker").loc[tickers, tickers].astype(float)
    cov_matrix = cov_indexed.to_numpy(dtype=float)
    cov_matrix = 0.5 * (cov_matrix + cov_matrix.T)

    return tickers, pivot_returns, cov_matrix


def compute_correlation_clusters(
    tickers: List[str],
    daily_cov: np.ndarray,
    n_clusters: Optional[int] = None,
) -> Tuple[Dict[str, Tuple[int, str]], List[Dict[str, Any]]]:
    n_assets = len(tickers)
    std_devs = np.sqrt(np.maximum(np.diag(daily_cov), 1e-12))
    denom = np.outer(std_devs, std_devs)
    corr = np.divide(daily_cov, denom, out=np.zeros_like(daily_cov), where=denom > 0)
    corr = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)

    target_clusters = n_clusters or (min(5, max(2, n_assets // 6)) if n_assets >= 4 else min(2, n_assets))
    target_clusters = max(1, min(target_clusters, n_assets))

    if target_clusters == 1 or n_assets < 2:
        labels = np.ones(n_assets, dtype=int)
    else:
        dist = np.sqrt(np.maximum(2.0 * (1.0 - corr), 0.0))
        np.fill_diagonal(dist, 0.0)
        condensed = squareform(dist, checks=False)
        linkage_matrix = linkage(condensed, method="average")
        labels = fcluster(linkage_matrix, t=target_clusters, criterion="maxclust")

    # Remap cluster IDs to sequential 1..K ordered by first appearance
    unique_order: Dict[int, int] = {}
    remapped: List[int] = []
    for raw_label in labels.tolist():
        if raw_label not in unique_order:
            unique_order[raw_label] = len(unique_order) + 1
        remapped.append(unique_order[raw_label])

    ticker_cluster_map: Dict[str, Tuple[int, str]] = {}
    cluster_members: Dict[int, List[int]] = {}
    for idx, ticker in enumerate(tickers):
        cid = remapped[idx]
        label = f"Cụm {cid}"
        ticker_cluster_map[ticker] = (cid, label)
        cluster_members.setdefault(cid, []).append(idx)

    clusters_summary: List[Dict[str, Any]] = []
    for cid in sorted(cluster_members.keys()):
        member_indices = cluster_members[cid]
        member_tickers = [tickers[i] for i in member_indices]
        if len(member_indices) > 1:
            sub_corr = corr[np.ix_(member_indices, member_indices)]
            upper_vals = sub_corr[np.triu_indices(len(member_indices), k=1)]
            avg_corr = float(np.mean(upper_vals))
        else:
            avg_corr = 1.0

        clusters_summary.append(
            {
                "cluster_id": cid,
                "cluster_label": f"Cụm {cid}",
                "tickers": member_tickers,
                "avg_correlation": round(avg_corr, 4),
            }
        )

    return ticker_cluster_map, clusters_summary


def _portfolio_stats(
    weights: np.ndarray,
    annual_returns: np.ndarray,
    annual_cov: np.ndarray,
    risk_free_rate: float,
) -> Tuple[float, float, float]:
    port_return = float(np.dot(weights, annual_returns))
    port_variance = float(np.dot(weights.T, np.dot(annual_cov, weights)))
    port_vol = math.sqrt(max(port_variance, 1e-12))
    sharpe = (port_return - risk_free_rate) / port_vol if port_vol > 0 else 0.0
    return port_return, port_vol, sharpe


def _normalize_weights(weights: np.ndarray, max_weight: float) -> np.ndarray:
    clipped = np.clip(weights, 0.0, max_weight)
    total = float(np.sum(clipped))
    if total <= 0:
        return np.full(len(weights), 1.0 / len(weights))
    normalized = clipped / total
    if float(np.max(normalized)) > max_weight + 1e-6:
        # Iterative water-filling projection onto simplex with upper bound
        w = normalized.copy()
        for _ in range(10):
            excess = np.maximum(w - max_weight, 0.0)
            if float(np.sum(excess)) <= 1e-9:
                break
            w = np.minimum(w, max_weight)
            free_mask = w < (max_weight - 1e-9)
            if not np.any(free_mask):
                break
            w[free_mask] += float(np.sum(excess)) * (w[free_mask] / max(float(np.sum(w[free_mask])), 1e-12))
        normalized = w / float(np.sum(w))
    return normalized


def _solve_min_volatility(
    annual_cov: np.ndarray,
    bounds: List[Tuple[float, float]],
    init_weights: np.ndarray,
) -> np.ndarray:
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    result = minimize(
        lambda w: math.sqrt(max(float(np.dot(w.T, np.dot(annual_cov, w))), 1e-12)),
        init_weights,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 500, "ftol": 1e-9},
    )
    return result.x if result.success else init_weights


def _solve_max_sharpe(
    annual_returns: np.ndarray,
    annual_cov: np.ndarray,
    risk_free_rate: float,
    bounds: List[Tuple[float, float]],
    init_weights: np.ndarray,
) -> np.ndarray:
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

    def neg_sharpe(w: np.ndarray) -> float:
        ret, vol, _ = _portfolio_stats(w, annual_returns, annual_cov, risk_free_rate)
        return -(ret - risk_free_rate) / max(vol, 1e-12)

    result = minimize(
        neg_sharpe,
        init_weights,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 500, "ftol": 1e-9},
    )
    return result.x if result.success else init_weights


def _solve_max_return(
    annual_returns: np.ndarray,
    bounds: List[Tuple[float, float]],
    init_weights: np.ndarray,
) -> np.ndarray:
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    result = minimize(
        lambda w: -float(np.dot(w, annual_returns)),
        init_weights,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 500, "ftol": 1e-9},
    )
    return result.x if result.success else init_weights


def _solve_target_return(
    target_return: float,
    annual_returns: np.ndarray,
    annual_cov: np.ndarray,
    bounds: List[Tuple[float, float]],
    init_weights: np.ndarray,
) -> Optional[np.ndarray]:
    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        {"type": "eq", "fun": lambda w: float(np.dot(w, annual_returns)) - target_return},
    ]
    result = minimize(
        lambda w: math.sqrt(max(float(np.dot(w.T, np.dot(annual_cov, w))), 1e-12)),
        init_weights,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 500, "ftol": 1e-9},
    )
    return result.x if result.success else None


def optimize_markowitz_portfolio(
    df_returns: pd.DataFrame,
    df_covariance: pd.DataFrame,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    max_weight: float = DEFAULT_MAX_WEIGHT,
    frontier_points: int = DEFAULT_FRONTIER_POINTS,
    generated_at: Optional[str] = None,
) -> Dict[str, Any]:
    tickers, pivot_returns, daily_cov = _align_inputs(df_returns, df_covariance)
    n_assets = len(tickers)
    effective_max_weight = min(1.0, max(max_weight, 1.0 / n_assets))

    daily_mean = pivot_returns.mean(axis=0).to_numpy(dtype=float)
    annual_returns = daily_mean * TRADING_DAYS_PER_YEAR
    annual_cov = daily_cov * TRADING_DAYS_PER_YEAR
    annual_cov = 0.5 * (annual_cov + annual_cov.T) + np.eye(n_assets) * 1e-10

    ticker_cluster_map, clusters_summary = compute_correlation_clusters(tickers, daily_cov)
    asset_vols = np.sqrt(np.maximum(np.diag(annual_cov), 1e-12))

    assets_payload = [
        {
            "ticker": ticker,
            "cluster_id": ticker_cluster_map[ticker][0],
            "cluster_label": ticker_cluster_map[ticker][1],
            "annual_return": round(float(annual_returns[idx]), 6),
            "annual_volatility": round(float(asset_vols[idx]), 6),
        }
        for idx, ticker in enumerate(tickers)
    ]

    bounds = [(0.0, effective_max_weight) for _ in range(n_assets)]
    equal_weights = np.full(n_assets, 1.0 / n_assets, dtype=float)

    min_vol_weights = _normalize_weights(
        _solve_min_volatility(annual_cov, bounds, equal_weights),
        effective_max_weight,
    )
    max_sharpe_weights = _normalize_weights(
        _solve_max_sharpe(annual_returns, annual_cov, risk_free_rate, bounds, equal_weights),
        effective_max_weight,
    )
    max_ret_weights = _normalize_weights(
        _solve_max_return(annual_returns, bounds, equal_weights),
        effective_max_weight,
    )

    strategy_defs = [
        ("max_sharpe", "Max Sharpe Ratio", max_sharpe_weights),
        ("min_volatility", "Min Volatility", min_vol_weights),
        ("equal_weight", "Equal Weight (VN30)", equal_weights),
    ]

    strategies_payload: Dict[str, Any] = {}
    for key, label, weights in strategy_defs:
        ret, vol, sharpe = _portfolio_stats(weights, annual_returns, annual_cov, risk_free_rate)
        allocations = []
        for idx, ticker in enumerate(tickers):
            w_val = float(weights[idx])
            cid, clabel = ticker_cluster_map[ticker]
            allocations.append(
                {
                    "ticker": ticker,
                    "cluster_id": cid,
                    "cluster_label": clabel,
                    "weight": round(w_val, 6),
                    "annual_return": round(float(annual_returns[idx]), 6),
                    "annual_volatility": round(float(asset_vols[idx]), 6),
                }
            )
        allocations.sort(key=lambda item: item["weight"], reverse=True)
        strategies_payload[key] = {
            "strategy": key,
            "label": label,
            "expected_return": round(ret, 6),
            "volatility": round(vol, 6),
            "sharpe_ratio": round(sharpe, 6),
            "active_positions": sum(1 for item in allocations if item["weight"] > 0.005),
            "allocations": allocations,
        }

    min_ret = float(np.dot(min_vol_weights, annual_returns))
    max_ret = float(np.dot(max_ret_weights, annual_returns))
    target_grid = np.linspace(min_ret, max(max_ret, min_ret + 1e-6), frontier_points)

    frontier_payload: List[Dict[str, float]] = []
    prev_weights = min_vol_weights
    for target in target_grid:
        solved = _solve_target_return(float(target), annual_returns, annual_cov, bounds, prev_weights)
        if solved is None:
            continue
        solved_norm = _normalize_weights(solved, effective_max_weight)
        prev_weights = solved_norm
        f_ret, f_vol, f_sharpe = _portfolio_stats(solved_norm, annual_returns, annual_cov, risk_free_rate)
        frontier_payload.append(
            {
                "expected_return": round(f_ret, 6),
                "volatility": round(f_vol, 6),
                "sharpe_ratio": round(f_sharpe, 6),
            }
        )

    if not frontier_payload:
        for key in ["min_volatility", "max_sharpe"]:
            s = strategies_payload[key]
            frontier_payload.append(
                {
                    "expected_return": s["expected_return"],
                    "volatility": s["volatility"],
                    "sharpe_ratio": s["sharpe_ratio"],
                }
            )

    returns_matrix = pivot_returns.to_numpy(dtype=float)
    cum_max_sharpe = 100.0 * np.cumprod(1.0 + returns_matrix @ max_sharpe_weights)
    cum_min_vol = 100.0 * np.cumprod(1.0 + returns_matrix @ min_vol_weights)
    cum_equal = 100.0 * np.cumprod(1.0 + returns_matrix @ equal_weights)

    backtest_series: List[Dict[str, Any]] = []
    for idx, dt in enumerate(pivot_returns.index.tolist()):
        time_str = dt.isoformat() if hasattr(dt, "isoformat") else str(dt)
        backtest_series.append(
            {
                "time": time_str,
                "max_sharpe": round(float(cum_max_sharpe[idx]), 4),
                "min_volatility": round(float(cum_min_vol[idx]), 4),
                "equal_weight": round(float(cum_equal[idx]), 4),
            }
        )

    return {
        "generated_at": generated_at or pd.Timestamp.utcnow().isoformat(),
        "risk_free_rate": risk_free_rate,
        "max_weight_cap": round(effective_max_weight, 4),
        "trading_days_per_year": TRADING_DAYS_PER_YEAR,
        "ticker_count": n_assets,
        "clusters": clusters_summary,
        "assets": assets_payload,
        "strategies": strategies_payload,
        "efficient_frontier": frontier_payload,
        "backtest_series": backtest_series,
    }


def build_markowitz_from_local_api(
    export_root: Optional[str] = None,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    max_weight: float = DEFAULT_MAX_WEIGHT,
) -> Path:
    """Fallback local runner: build markowitz.json from existing data/api/tickers and covariance JSON."""
    root = Path(export_root or get_local_api_export_root())
    cov_path = root / "covariance" / "matrix.json"
    tickers_dir = root / "tickers"
    if not cov_path.exists() or not tickers_dir.exists():
        raise FileNotFoundError(
            f"Local API export data not found under {root}. Run export_gold_for_api.py first."
        )

    cov_payload = json.loads(cov_path.read_text(encoding="utf-8"))
    cov_tickers = cov_payload["tickers"]
    cov_rows = []
    for ticker, row_vals in zip(cov_tickers, cov_payload["matrix"]):
        row = {"ticker": ticker}
        for col_ticker, val in zip(cov_tickers, row_vals):
            row[col_ticker] = val
        cov_rows.append(row)
    df_covariance = pd.DataFrame(cov_rows)

    return_records: List[Dict[str, Any]] = []
    for ticker in cov_tickers:
        ticker_file = tickers_dir / f"{ticker}.json"
        if not ticker_file.exists():
            continue
        detail = json.loads(ticker_file.read_text(encoding="utf-8"))
        for point in detail.get("daily_returns", []):
            return_records.append(
                {
                    "time": point["time"],
                    "ticker": point["ticker"],
                    "daily_return": point["daily_return"],
                }
            )
    df_returns = pd.DataFrame(return_records)

    payload = optimize_markowitz_portfolio(
        df_returns=df_returns,
        df_covariance=df_covariance,
        risk_free_rate=risk_free_rate,
        max_weight=max_weight,
    )

    portfolio_dir = root / "portfolio"
    portfolio_dir.mkdir(parents=True, exist_ok=True)
    target_path = portfolio_dir / "markowitz.json"
    tmp_path = portfolio_dir / "markowitz.json.tmp"
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, target_path)

    meta_path = root / "metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta.setdefault("datasets", {})["portfolio"] = "portfolio/markowitz.json"
        meta_tmp = root / "metadata.json.tmp"
        meta_tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(meta_tmp, meta_path)

    LOGGER.info("Successfully generated Markowitz portfolio JSON at %s", target_path)
    return target_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Markowitz portfolio optimization from local API exports.")
    parser.add_argument("--export-root", type=str, default=get_local_api_export_root())
    parser.add_argument("--risk-free-rate", type=float, default=DEFAULT_RISK_FREE_RATE)
    parser.add_argument("--max-weight", type=float, default=DEFAULT_MAX_WEIGHT)
    args = parser.parse_args()

    build_markowitz_from_local_api(
        export_root=args.export_root,
        risk_free_rate=args.risk_free_rate,
        max_weight=args.max_weight,
    )


if __name__ == "__main__":
    main()

