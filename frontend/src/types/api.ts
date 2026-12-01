export type DateRange = {
  start: string | null;
  end: string | null;
};

export type HealthResponse = {
  status: string;
  latest_data_date: string | null;
  generated_at: string | null;
  available_tickers: string[];
};

export type MetadataResponse = {
  generated_at: string;
  source_gold_root: string;
  latest_data_date: string | null;
  date_range: DateRange;
  available_tickers: string[];
  datasets: {
    overview: string;
    tickers: string;
    covariance: string;
    portfolio?: string;
  };
  totals: {
    ticker_count: number;
    market_points: number;
    ticker_monthly_points: number;
    daily_return_points: number;
  };
};

export type MarketSnapshot = {
  time: string;
  avg_close_price: number;
  total_volume: number;
  avg_daily_return: number;
  ticker_count: number;
};

export type OverviewResponse = {
  latest_snapshot: MarketSnapshot | null;
  series: MarketSnapshot[];
};

export type TickerListItem = {
  ticker: string;
  latest_month: string | null;
  date_range: DateRange;
  points: {
    monthly_summary: number;
    daily_returns: number;
  };
};

export type MonthlySummaryPoint = {
  ticker: string;
  year: number;
  month: number;
  avg_close_price: number;
  monthly_volatility_range: number;
  avg_daily_return: number;
  total_volume: number;
};

export type DailyReturnPoint = {
  time: string;
  ticker: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  daily_return: number;
};

export type TickerDetailResponse = {
  ticker: string;
  date_range: DateRange;
  monthly_summary: MonthlySummaryPoint[];
  daily_returns: DailyReturnPoint[];
};

export type CovarianceResponse = {
  tickers: string[];
  matrix: number[][];
};

export type StrategyKey = "max_sharpe" | "min_volatility" | "equal_weight";

export type AssetAllocationItem = {
  ticker: string;
  cluster_id: number;
  cluster_label: string;
  weight: number;
  annual_return: number;
  annual_volatility: number;
};

export type PortfolioStrategySummary = {
  strategy: StrategyKey;
  label: string;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  active_positions: number;
  allocations: AssetAllocationItem[];
};

export type ClusterSummary = {
  cluster_id: number;
  cluster_label: string;
  tickers: string[];
  avg_correlation: number;
};

export type AssetSummary = {
  ticker: string;
  cluster_id: number;
  cluster_label: string;
  annual_return: number;
  annual_volatility: number;
};

export type FrontierPoint = {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
};

export type BacktestPoint = {
  time: string;
  max_sharpe: number;
  min_volatility: number;
  equal_weight: number;
};

export type MarkowitzOptimizationResponse = {
  generated_at: string;
  selected_strategy: StrategyKey;
  risk_free_rate: number;
  max_weight_cap: number;
  trading_days_per_year: number;
  ticker_count: number;
  highlighted_strategy: PortfolioStrategySummary;
  clusters: ClusterSummary[];
  assets: AssetSummary[];
  strategies: Record<StrategyKey, PortfolioStrategySummary>;
  efficient_frontier: FrontierPoint[];
  backtest_series: BacktestPoint[];
};
