from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.covariance import router as covariance_router
from backend.app.api.health import router as health_router
from backend.app.api.overview import router as overview_router
from backend.app.api.portfolio import router as portfolio_router
from backend.app.api.ticker import router as ticker_router
from backend.app.core.config import APP_NAME, DEFAULT_CORS_ORIGINS

app = FastAPI(title=APP_NAME)
app.add_middleware(
    CORSMiddleware,
    allow_origins=DEFAULT_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(overview_router)
app.include_router(ticker_router)
app.include_router(covariance_router)
app.include_router(portfolio_router)
