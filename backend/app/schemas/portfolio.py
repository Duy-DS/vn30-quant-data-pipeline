from typing import Literal

from pydantic import BaseModel

StrategyKey = Literal["max_sharpe", "min_volatility", "equal_weight"]


class AssetAllocationItem(BaseModel):
    ticker: str
    cluster_id: int
    cluster_label: str
    weight: float
    annual_return: float
    annual_volatility: float


class PortfolioStrategySummary(BaseModel):
    strategy: StrategyKey
    label: str
    expected_return: float
    volatility: float
    sharpe_ratio: float
    active_positions: int
    allocations: list[AssetAllocationItem]


class ClusterSummary(BaseModel):
    cluster_id: int
    cluster_label: str
    tickers: list[str]
    avg_correlation: float


class AssetSummary(BaseModel):
    ticker: str
    cluster_id: int
    cluster_label: str
    annual_return: float
    annual_volatility: float


class FrontierPoint(BaseModel):
    expected_return: float
    volatility: float
    sharpe_ratio: float


class BacktestPoint(BaseModel):
    time: str
    max_sharpe: float
    min_volatility: float
    equal_weight: float


class MarkowitzOptimizationResponse(BaseModel):
    generated_at: str
    selected_strategy: StrategyKey
    risk_free_rate: float
    max_weight_cap: float
    trading_days_per_year: int
    ticker_count: int
    highlighted_strategy: PortfolioStrategySummary
    clusters: list[ClusterSummary]
    assets: list[AssetSummary]
    strategies: dict[StrategyKey, PortfolioStrategySummary]
    efficient_frontier: list[FrontierPoint]
    backtest_series: list[BacktestPoint]

