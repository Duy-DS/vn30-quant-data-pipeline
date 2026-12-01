from pydantic import BaseModel


class CovarianceResponse(BaseModel):
    tickers: list[str]
    matrix: list[list[float]]
