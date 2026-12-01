from pydantic import BaseModel

from backend.app.schemas.common import DateRange


class TickerPoints(BaseModel):
    monthly_summary: int
    daily_returns: int


class TickerListItem(BaseModel):
    ticker: str
    latest_month: str | None = None
    date_range: DateRange
    points: TickerPoints


class MonthlySummaryPoint(BaseModel):
    ticker: str
    year: int
    month: int
    avg_close_price: float
    monthly_volatility_range: float
    avg_daily_return: float
    total_volume: int


class DailyReturnPoint(BaseModel):
    time: str
    ticker: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    daily_return: float


class TickerDetailResponse(BaseModel):
    ticker: str
    date_range: DateRange
    monthly_summary: list[MonthlySummaryPoint]
    daily_returns: list[DailyReturnPoint]
