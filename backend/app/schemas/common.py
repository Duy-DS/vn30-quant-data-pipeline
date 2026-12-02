from typing import Optional

from pydantic import BaseModel


class DateRange(BaseModel):
    start: Optional[str] = None
    end: Optional[str] = None


class DatasetIndex(BaseModel):
    overview: str
    tickers: str
    covariance: str
    portfolio: Optional[str] = None


class Totals(BaseModel):
    ticker_count: int
    market_points: int
    ticker_monthly_points: int
    daily_return_points: int


class MetadataResponse(BaseModel):
    generated_at: str
    source_gold_root: str
    latest_data_date: Optional[str] = None
    date_range: DateRange
    available_tickers: list[str]
    datasets: DatasetIndex
    totals: Totals


class HealthResponse(BaseModel):
    status: str
    latest_data_date: Optional[str] = None
    generated_at: Optional[str] = None
    available_tickers: list[str]
