from typing import Optional

from pydantic import BaseModel


class MarketSnapshot(BaseModel):
    time: str
    avg_close_price: float
    total_volume: int
    avg_daily_return: float
    ticker_count: int


class OverviewResponse(BaseModel):
    latest_snapshot: Optional[MarketSnapshot] = None
    series: list[MarketSnapshot]
