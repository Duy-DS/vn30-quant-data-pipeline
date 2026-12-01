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
