# Đặc tả Giao tiếp Backend API (FastAPI Reference)

Tài liệu này đặc tả toàn bộ giao diện lập trình ứng dụng (REST API) của **VN30 Dashboard API**, được trích xuất trực tiếp từ mã nguồn trong thư mục `backend/app/` và dữ liệu mẫu thực tế tại `data/api/`.

---

## 1. Kiến trúc Phân tầng Backend

Backend được xây dựng bằng **FastAPI** theo mô hình phân tầng chỉ đọc (`Router -> Service -> Repository`):

1. **Entrypoint & Middleware ([backend/app/main.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/main.py)):**
   - Khởi tạo `FastAPI(title="VN30 Dashboard API")` (từ `APP_NAME` trong [backend/app/core/config.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/core/config.py)).
   - Bật `CORSMiddleware` với `allow_origins=["*"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.
   - Đăng ký 4 router: `health_router`, `overview_router`, `ticker_router`, `covariance_router`.
2. **Router Layer (`backend/app/api/`):** Định nghĩa HTTP route, parse tham số, validate dữ liệu đầu ra bằng Pydantic và ánh xạ ngoại lệ thành mã lỗi HTTP (`404`, `503`).
3. **Service Layer (`backend/app/services/`):** Xử lý logic nghiệp vụ đọc/lọc dữ liệu (ví dụ: tổng hợp payload `/health` từ `metadata.json`, lọc ma trận con trong `CovarianceService.get_covariance()`).
4. **Repository Layer ([backend/app/repositories/export_repository.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/repositories/export_repository.py)):** Lớp `ExportRepository` đọc các tệp JSON từ thư mục `data/api/` (xác định qua `get_export_root()`).

---

## 2. Danh sách HTTP Endpoints

Tất cả các endpoint đều sử dụng phương thức `GET`, không yêu cầu xác thực và trả về định dạng `application/json`.

| Method | URL Path | Router File | Query / Path Params | Response Model | Status Codes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | [health.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/health.py) | Không có | `HealthResponse` | `200`, `503` |
| `GET` | `/api/v1/meta` | [health.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/health.py) | Không có | `MetadataResponse` | `200`, `503` |
| `GET` | `/api/v1/overview` | [overview.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/overview.py) | Không có | `OverviewResponse` | `200`, `503` |
| `GET` | `/api/v1/tickers` | [ticker.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/ticker.py) | Không có | `list[TickerListItem]` | `200`, `503` |
| `GET` | `/api/v1/tickers/{ticker}` | [ticker.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/ticker.py) | Path: `ticker: str` (tự động `strip().upper()`) | `TickerDetailResponse` | `200`, `404`, `503` |
| `GET` | `/api/v1/covariance` | [covariance.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/api/covariance.py) | Query: `tickers: str \| None` (danh sách mã cách nhau bởi dấu phẩy) | `CovarianceResponse` | `200`, `404`, `503` |
| `GET` | `/api/v1/portfolio/optimize` | [portfolio.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/vn30-quant-data-pipeline/backend/app/api/portfolio.py) | Query: `strategy: Literal["max_sharpe", "min_volatility", "equal_weight"]` | `MarkowitzOptimizationResponse` | `200`, `422`, `503` |

---

## 3. Chi tiết Schema & Ví dụ Response

### 3.1. `GET /health`
- **Pydantic Schema ([backend/app/schemas/common.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/common.py)):**
  - `HealthResponse`: `status: str`, `latest_data_date: Optional[str] = None`, `generated_at: Optional[str] = None`, `available_tickers: list[str]`.
- **Ví dụ Response (`200 OK`):**
```json
{
  "status": "ok",
  "latest_data_date": "2025-11-28",
  "generated_at": "2026-03-15T09:35:39.500264+00:00",
  "available_tickers": ["ACB", "BCM", "BID", "..."]
}
```

### 3.2. `GET /api/v1/meta`
- **Pydantic Schema ([backend/app/schemas/common.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/common.py)):**
  - `DateRange`: `start: Optional[str] = None`, `end: Optional[str] = None`
  - `DatasetIndex`: `overview: str`, `tickers: str`, `covariance: str`
  - `Totals`: `ticker_count: int`, `market_points: int`, `ticker_monthly_points: int`, `daily_return_points: int`
  - `MetadataResponse`: `generated_at: str`, `source_gold_root: str`, `latest_data_date: Optional[str] = None`, `date_range: DateRange`, `available_tickers: list[str]`, `datasets: DatasetIndex`, `totals: Totals`
- **Ví dụ Response (`200 OK`, từ `data/api/metadata.json`):**
```json
{
  "generated_at": "2026-03-15T09:35:39.500264+00:00",
  "source_gold_root": "hdfs://namenode:9000/stock-portfolio/gold",
  "latest_data_date": "2025-11-28",
  "date_range": {
    "start": "2020-01-03",
    "end": "2025-11-28"
  },
  "available_tickers": ["ACB", "BCM", "BID", "..."],
  "datasets": {
    "overview": "overview/market_daily_summary.json",
    "tickers": "tickers/list.json",
    "covariance": "covariance/matrix.json"
  },
  "totals": {
    "ticker_count": 30,
    "market_points": 1475,
    "ticker_monthly_points": 2116,
    "daily_return_points": 43946
  }
}
```

### 3.3. `GET /api/v1/overview`
- **Pydantic Schema ([backend/app/schemas/overview.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/overview.py)):**
  - `MarketSnapshot`: `time: str`, `avg_close_price: float`, `total_volume: int`, `avg_daily_return: float`, `ticker_count: int`
  - `OverviewResponse`: `latest_snapshot: Optional[MarketSnapshot] = None`, `series: list[MarketSnapshot]`
- **Ví dụ Response (`200 OK`, rút gọn từ `data/api/overview/market_daily_summary.json`):**
```json
{
  "latest_snapshot": {
    "time": "2025-11-28",
    "avg_close_price": 50.87,
    "total_volume": 236224722,
    "avg_daily_return": -0.0012,
    "ticker_count": 30
  },
  "series": [
    {
      "time": "2020-01-03",
      "avg_close_price": 31.53,
      "total_volume": 36290375,
      "avg_daily_return": -0.0022,
      "ticker_count": 29
    }
  ]
}
```

### 3.4. `GET /api/v1/tickers`
- **Pydantic Schema ([backend/app/schemas/ticker.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/ticker.py)):**
  - `TickerPoints`: `monthly_summary: int`, `daily_returns: int`
  - `TickerListItem`: `ticker: str`, `latest_month: str | None = None`, `date_range: DateRange`, `points: TickerPoints`
- **Ví dụ Response (`200 OK`, rút gọn từ `data/api/tickers/list.json`):**
```json
[
  {
    "ticker": "ACB",
    "latest_month": "2025-11",
    "date_range": {
      "start": "2020-01-03",
      "end": "2025-11-28"
    },
    "points": {
      "monthly_summary": 71,
      "daily_returns": 1475
    }
  }
]
```

### 3.5. `GET /api/v1/tickers/{ticker}`
- **Pydantic Schema ([backend/app/schemas/ticker.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/ticker.py)):**
  - `MonthlySummaryPoint`: `ticker: str`, `year: int`, `month: int`, `avg_close_price: float`, `monthly_volatility_range: float`, `avg_daily_return: float`, `total_volume: int`
  - `DailyReturnPoint`: `time: str`, `ticker: str`, `open: float`, `high: float`, `low: float`, `close: float`, `volume: int`, `daily_return: float`
  - `TickerDetailResponse`: `ticker: str`, `date_range: DateRange`, `monthly_summary: list[MonthlySummaryPoint]`, `daily_returns: list[DailyReturnPoint]`
- **Ví dụ Response (`200 OK`, rút gọn từ `data/api/tickers/ACB.json`):**
```json
{
  "ticker": "ACB",
  "date_range": {
    "start": "2020-01-03",
    "end": "2025-11-28"
  },
  "monthly_summary": [
    {
      "ticker": "ACB",
      "year": 2020,
      "month": 1,
      "avg_close_price": 6.72,
      "monthly_volatility_range": 0.78,
      "avg_daily_return": 0.0002,
      "total_volume": 36837819
    }
  ],
  "daily_returns": [
    {
      "time": "2020-01-03",
      "ticker": "ACB",
      "open": 6.53,
      "high": 6.58,
      "low": 6.5,
      "close": 6.53,
      "volume": 1166341,
      "daily_return": 0.0
    }
  ]
}
```

### 3.6. `GET /api/v1/covariance`
- **Tham số tùy chọn:** `?tickers=ACB,VCB,FPT`. Nếu truyền `tickers`, `CovarianceService` sẽ chuẩn hóa `strip().upper()`, loại bỏ trùng lặp và trích xuất ma trận con tương ứng theo đúng thứ tự yêu cầu. Nếu bỏ trống, trả về toàn bộ ma trận $30 \times 30$.
- **Pydantic Schema ([backend/app/schemas/covariance.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/schemas/covariance.py)):**
  - `CovarianceResponse`: `tickers: list[str]`, `matrix: list[list[float]]`
- **Ví dụ Response (`200 OK` với `?tickers=AAA,BBB`):**
```json
{
  "tickers": ["AAA", "BBB"],
  "matrix": [
    [0.1, 0.01],
    [0.01, 0.2]
  ]
}
```

### 3.7. `GET /api/v1/portfolio/optimize`
- **Tham số tùy chọn:** `?strategy=max_sharpe` (`max_sharpe`, `min_volatility`, `equal_weight`). Mặc định là `max_sharpe`.
- **Pydantic Schema ([backend/app/schemas/portfolio.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/vn30-quant-data-pipeline/backend/app/schemas/portfolio.py)):**
  - `MarkowitzOptimizationResponse`: `generated_at`, `selected_strategy`, `risk_free_rate`, `max_weight_cap`, `trading_days_per_year`, `ticker_count`, `highlighted_strategy` (`PortfolioStrategySummary`), `clusters` (`list[ClusterSummary]`), `assets` (`list[AssetSummary]`), `strategies`, `efficient_frontier` (`list[FrontierPoint]`), `backtest_series` (`list[BacktestPoint]`).
- **Nguồn dữ liệu tĩnh (`ADR-001`):** Đọc chỉ-đọc từ `data/api/portfolio/markowitz.json` (tạo bởi `src/gold/markowitz_optimizer.py` hoặc `src/serving/export_gold_for_api.py`).

---

## 4. Cơ chế Xử lý Lỗi

| Tình huống lỗi | Exception nội bộ | HTTP Status | Chi tiết (`detail`) |
| :--- | :--- | :--- | :--- |
| Thiếu tệp JSON export (`metadata.json`, `market_daily_summary.json`, `list.json`, `matrix.json`) hoặc tệp JSON bị hỏng cú pháp (`JSONDecodeError`) | `ExportDataNotReadyError` | `503 Service Unavailable` | `"Export file not found: <path>"` hoặc `"Export file is not valid JSON: <path>"` |
| Mã cổ phiếu không tồn tại trong `data/api/tickers/<TICKER>.json` hoặc rỗng | `ExportResourceNotFoundError` | `404 Not Found` | `"Export file not found: <path>"` hoặc `"Ticker is required."` |
| Không có mã nào trong query `?tickers=...` của `/api/v1/covariance` tồn tại trong `matrix.json` | `ExportResourceNotFoundError` | `404 Not Found` | `"No requested tickers exist in the covariance export."` |
| Khởi tạo `ExportRepository` với đường dẫn dạng URI chứa `://` (ví dụ `hdfs://...`) | `ValueError` | — (lỗi cấu hình) | `"Backend API chỉ hỗ trợ đường dẫn local cho dữ liệu export."` |

---

## 5. Tích hợp Frontend (`frontend/src/api/client.ts`)
Frontend sử dụng `API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"` cùng các hàm wrapper `getHealth()`, `getMeta()`, `getOverview()`, `listTickers()`, `getTickerDetail(ticker)`, `getCovariance(tickers)`. Lớp lỗi `ApiRequestError` tự động trích xuất trường `detail` từ JSON error response của FastAPI để hiển thị thông báo trên giao diện `DashboardPage` và `TickerPage`.

---

## Tài liệu liên quan
- [Đặc tả Kiến trúc Hệ thống](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/architecture.md)
- [Hướng dẫn Triển khai & Vận hành End-to-End](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/run-pipeline-guide.md)

