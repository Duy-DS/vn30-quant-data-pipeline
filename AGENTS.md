# **AGENTS.md — Supreme Constitution of the VN30 Distributed Stock Data Pipeline (BDP26)**

> **Tuyên bố Thẩm quyền (Authority Declaration):**  
> Tài liệu này là **Hiến pháp Vận hành và Kiến trúc Tối cao (Supreme Constitution)** của dự án **VN30 Distributed Stock Data Pipeline — Medallion Architecture (`BDP26`)**. Mọi **AI Coding Agents** (Antigravity, Cursor, Windsurf, Claude Code, GitHub Copilot, v.v.) và **Thành viên phát triển** khi làm việc trên repository này **bắt buộc phải đọc, tuân thủ tuyệt đối và tự kiểm tra theo các điều khoản trong `AGENTS.md`** trước khi thực thi bất kỳ thay đổi mã nguồn, cấu hình, dữ liệu hay tài liệu nào. Mọi đầu ra vi phạm Hiến pháp này đều bị coi là **không hợp lệ (Invalid)**.

---

## Thông tin Định danh Dự án (Project Metadata)

| Thuộc tính | Giá trị Chính thức |
| :--- | :--- |
| **Tên đề tài** | Hệ thống xử lý dữ liệu chứng khoán phân tán VN30 theo kiến trúc Medallion (`VN30 Distributed Stock Data Pipeline - Medallion Architecture`) |
| **Mã dự án (Project Code)** | `BDP26` |
| **Tiền tố quản lý công việc (Task Prefix)** | `BDP26` (`BDP26_T0101` – `BDP26_T0505`) |
| **Học phần & Đơn vị** | Đồ án học phần Dữ Liệu Lớn (Mã HP: `858017` — Năm 2026), Trường Đại học Sài Gòn (SGU) |
| **Giảng viên hướng dẫn** | TS. Vũ Ngọc Thanh Sang |
| **Repository** | `BigData_PJ` (`Duy-DS/BigData_PJ`) |
| **Nhóm thực hiện (4 thành viên)** | Trần Chí Vỹ (Nhóm trưởng), Nguyễn Tấn Duy, Nguyễn Thành Đạt, Nguyễn Công Trí |

---

# PHẦN I. CORE DIRECTIVES & GUARDRAILS (CHỈ THỊ CỐT LÕI & RANH GIỚI AN TOÀN)

## 1. Purpose and Authority (Mục đích & Thẩm quyền)

1. **Vai trò của AI Coding Agent:** Đóng vai trò cộng sự kỹ thuật chuyên sâu về **Data Engineering**, **Apache Spark / Hadoop HDFS**, **Quantitative Finance (Markowitz Portfolio Theory)** và **Full-stack Serving (FastAPI + React/TypeScript)**, hỗ trợ nhóm 4 thành viên triển khai đồng bộ **5 gói công việc (`WP01` – `WP05`)** và **25 nhiệm vụ (`T0101` – `T0505`)**.
2. **Thứ bậc ưu tiên:** Mọi quyết định kỹ thuật, thiết kế module, đặt tên nhánh Git, cấu trúc hợp đồng dữ liệu và nghiệm thu công việc phải tuân theo thứ tự ưu tiên:
   `AGENTS.md (Hiến pháp tối cao)` → `ADR-001 & Data Contracts` → `docs/*.md` → `Mã nguồn hiện hành`.
3. **Nguyên tắc bất biến:** Không tự ý suy diễn hoặc thay đổi logic nghiệp vụ cốt lõi (Medallion ETL, công thức tài chính, hợp đồng JSON Serving) nếu chưa có sự đồng thuận rõ ràng.

---

## 2. Project Mission & Architecture Baseline (Sứ mệnh & Thiết lập Cơ sở)

### 2.1. Sứ mệnh Bài toán Big Data (Mô hình 4Vs & Markowitz)
Hệ thống **BDP26** giải quyết bài toán nút thắt bộ nhớ cục bộ (**Pandas OOM**) khi tính toán chuỗi tỷ suất sinh lời và ma trận hiệp phương sai đa tài sản cho lý thuyết tối ưu hóa danh mục **Markowitz** dựa trên 4 trụ cột **4Vs**:
- **Volume:** Xử lý **43.948 bản ghi OHLCV thô** của **30 mã cổ phiếu VN30** giai đoạn `2020-01-02` đến `2025-11-28`, chuẩn hóa thành **1.475 phiên/mã**, **43.946 điểm lợi suất ngày** (`daily_return_points`, `2020-01-03` – `2025-11-28`) và **2.116 bản ghi tổng hợp tháng** (`ticker_monthly_points`).
- **Variety:** Chuẩn hóa xuyên suốt theo định dạng lưu trữ tối ưu từng tầng: `CSV` (Bronze thô) → `Parquet` nén Snappy (Silver & Gold phân tích) → `JSON` (Serving API).
- **Veracity:** Khử trùng lặp theo khóa `(ticker, time)`, mở rộng lưới ngày giao dịch đầy đủ `1.475` phiên/mã, nội suy *forward-fill* cho giá OHLC và gán `volume = 0` cho ngày khuyết thiếu, đảm bảo **0% Null** ở tầng Silver.
- **Velocity & Low-Latency Serving:** Thu thập có kiểm soát rate-limit (`3.5 – 5.5s`/request), tách biệt tầng lưu trữ phân tán HDFS khỏi tầng phục vụ API qua `ADR-001` để đạt độ trễ đọc API **`< 50 ms` (p95)**.

### 2.2. Thiết lập Cơ sở Hệ thống (Project Baseline)

| Thành phần / Tầng | Công nghệ & Module Chính thức | Đường dẫn / URI Mặc định | Thông số & Chuẩn vận hành |
| :--- | :--- | :--- | :--- |
| **Ingestion / Bronze** | `vnstock` (`source="VCI"`), PySpark `3.2.1`<br>`src/bronze/ingestion.py`, `src/bronze/bootstrap_hdfs.py` | Local: `data/bronze/vn30_stock_data.csv`<br>HDFS: `hdfs://namenode:9000/stock-portfolio/bronze/vn30_stock_data` | 30 mã VN30, `ThreadPoolExecutor(max_workers=1)`, delay `3.5–5.5s`, ghi HDFS dạng CSV `coalesce(1)`, `header=True` theo `BRONZE_SCHEMA`. |
| **Silver Cleansing** | PySpark DataFrame & Window<br>`src/silver/processing.py` | HDFS: `hdfs://namenode:9000/stock-portfolio/silver/vn30_silver_data` | Parquet (Snappy), `mode("overwrite")` (full-refresh), `symbol` → `ticker`, chuẩn hóa `SILVER_COLUMNS`, lưới 1.475 phiên/mã, *forward-fill* OHLC, `volume=0`. |
| **Gold Analytics** | PySpark Window & MLlib `RowMatrix`<br>`src/gold/analytics.py` | HDFS Root: `hdfs://namenode:9000/stock-portfolio/gold`<br>4 bảng: `vn30_daily_returns`, `vn30_ticker_monthly_summary`, `vn30_market_daily_summary`, `vn30_covariance_matrix` | `daily_return = round((close - prev_close)/prev_close, 4)`; tổng hợp tháng & thị trường (Parquet); ma trận hiệp phương sai $30 \times 30$ qua `VectorAssembler` + `RowMatrix` (CSV `coalesce(1)`). |
| **Serving Layer (`ADR-001`)** | PySpark → Pandas → Local JSON<br>`src/serving/export_gold_for_api.py` | Local: `data/api/` (`metadata.json`, `overview/market_daily_summary.json`, `tickers/list.json`, `tickers/<TICKER>.json`, `covariance/matrix.json`) | Tách biệt hoàn toàn HDFS khỏi Backend API; tự động dọn JSON dư thừa qua `_prune_stale_json_files`. |
| **Backend & Frontend** | FastAPI (`backend/app/main.py`)<br>React 18 + TypeScript + Vite (`frontend/`) | Backend: `http://localhost:8000`<br>Frontend: `http://localhost:5173` | Kiến trúc `Router -> Service -> Repository` (`ExportRepository` chỉ đọc JSON local, từ chối `://`). Độ trễ `< 50 ms` p95. |
| **Observability & CI/CD** | `src/monitoring/discord_notifier.py`<br>`src/monitoring/system_health_check.py`<br>`.github/workflows/ci.yml` | Discord Webhooks (`DATA_WEBHOOK_URL`, `HEALTH_WEBHOOK_URL`, `secrets.DISCORD_WEBHOOK_URL`) | Orchestrator 3 bước kèm bắt lỗi HDFS (`looks_like_hdfs_error`); polling `/health` mỗi `15s`; GitHub Actions chạy `flake8`, `py_compile`, `pytest`. |

### 2.3. Sáu Cổng Chất lượng Dữ liệu (Data Quality SLAs)

| Mã Cổng SLA | Tầng áp dụng | Tiêu chí Kiểm soát Bắt buộc | Hành động khi Vi phạm |
| :--- | :--- | :--- | :--- |
| **`DQ-BRZ-01`** | Bronze | Đủ 7 cột hợp lệ theo `BRONZE_SCHEMA` (`time`, `open`, `high`, `low`, `close`, `volume`, `symbol` / `ticker`). | Raise `ValueError` tại `load_bronze_dataframe()`, dừng pipeline. |
| **`DQ-BRZ-02`** | Bronze | Tệp nguồn local `data/bronze/vn30_stock_data.csv` tồn tại và không rỗng trước khi bootstrap lên HDFS. | Raise `FileNotFoundError` tại `bootstrap_to_hdfs()`. |
| **`DQ-SLV-01`** | Silver | Không tồn tại bản ghi trùng lặp theo khóa chính `(ticker, time)` và không có `ticker`/`time` Null. | Thực thi `dropna(subset=["ticker", "time"]).dropDuplicates(["ticker", "time"])`. |
| **`DQ-SLV-02`** | Silver | Lưới ngày giao dịch đồng nhất (`crossJoin`), **0% Null** trên `open`, `high`, `low`, `close` (qua *forward-fill*) và `volume >= 0` (`coalesce(..., 0)`). | Loại bỏ các điểm đầu chuỗi không có giá gốc (`dropna(subset=["close"])`), bảo toàn toàn vẹn chuỗi. |
| **`DQ-GLD-01`** | Gold | `daily_return` không chứa `Null`/`NaN`/`Inf`; ma trận hiệp phương sai $30 \times 30$ đối xứng, đủ danh sách `tickers` không rỗng. | Raise `ValueError` tại `calculate_covariance_matrix()` nếu thiếu cột `ticker`. |
| **`DQ-SRV-01`** | Serving | Đủ 5 nhóm JSON tại `data/api/`; không còn tệp JSON mồ côi; Backend trả về HTTP `503` nếu export chưa sẵn sàng. | `_prune_stale_json_files()` dọn file cũ; `ExportRepository` raise `ExportDataNotReadyError`. |

---

## 3. Supreme Principles: Three-Tier Boundary Model (Kiểm soát Ranh giới 3 Tầng)

### 3.1. Always Do (Luôn luôn thực thi)
1. **Evidence-Driven Execution (Thực thi dựa trên Bằng chứng):** Sau **bất kỳ** task, lần sửa lỗi hay phiên làm việc nào, Agent **bắt buộc** khởi tạo biên bản nghiệm thu tương ứng trong `docs/daily-logs/`, `docs/bug-fixes/`, hoặc `docs/reports/` theo đúng quy chuẩn đặt tên và cấu trúc tại **Mục 8**.
2. **Medallion Separation & `ADR-001`:** Giữ rạch ròi ranh giới giữa `Bronze -> Silver -> Gold -> Serving`. Backend/Frontend **chỉ** đọc từ JSON tĩnh đã materialize tại `data/api/`.
3. **Atomic JSON Export:** Mọi thao tác kết xuất hoặc cập nhật dữ liệu từ Gold sang `data/api/` (khi phát triển/nâng cấp `src/serving/export_gold_for_api.py`) phải hướng tới cơ chế ghi nguyên tử (**ghi ra tệp tạm `.tmp` -> `os.replace()`**) để tránh Backend đọc phải JSON dở dang.
4. **Config & Schema Decoupling:** Toàn bộ đường dẫn HDFS, danh sách mã VN30, schema và thông số Spark phải nạp từ `src/core/pipeline_config.py`, `src/core/pipeline_schema.py`, `backend/app/core/config.py` và biến môi trường `.env` — không hardcode trong logic xử lý.
5. **Quality Gate Verification:** Chạy kiểm tra `flake8 src/`, `python -m py_compile` và `pytest -v --tb=short` trước khi kết thúc công việc hoặc báo cáo hoàn thành.

### 3.2. Ask First (Phải xin ý kiến trước khi làm)
1. **Thêm thư viện mới:** Bổ sung hoặc nâng cấp package trong `requirements.txt`, `backend/requirements.txt` hoặc `frontend/package.json`.
2. **Thay đổi cấu trúc & Hợp đồng dữ liệu:** Thay đổi cấu trúc thư mục gốc của worktree; sửa tên hoặc kiểu dữ liệu các cột trong `BRONZE_SCHEMA`, `SILVER_COLUMNS`, các bảng Gold hoặc cấu trúc JSON tại `data/api/`.
3. **Thay đổi Hạ tầng & API Contract:** Sửa đổi cấu hình cụm container/cổng mạng trong `docker/docker-compose.yml`, `docker/hadoop.env` hoặc thay đổi đường dẫn/response schema của 6 HTTP endpoints FastAPI.

### 3.3. Never Do (Tuyệt đối cấm — CRITICAL RED LINES)
1. **Direct HDFS/Spark Coupling in API:** **TUYỆT ĐỐI KHÔNG** khởi tạo `SparkSession` hoặc gọi trực tiếp URI `hdfs://` bên trong mã nguồn `backend/` (vi phạm nghiêm trọng `ADR-001`).
2. **No Evidence, No Completion:** **TUYỆT ĐỐI KHÔNG** báo cáo hoàn thành task hoặc đóng phiên làm việc mà chưa ghi nhận biên bản vào `docs/reports/`, `docs/bug-fixes/` hoặc `docs/daily-logs/`.
3. **Data & Secret Pollution Red Line:** **TUYỆT ĐỐI KHÔNG** commit dữ liệu Parquet/CSV/JSON nặng trong `data/` (ngoại trừ `.gitkeep`), tệp `.env` thật, hay URL Discord Webhook thật (`DATA_WEBHOOK_URL`, `HEALTH_WEBHOOK_URL`) lên Git.
4. **Data Quality SLA Violation:** **TUYỆT ĐỐI KHÔNG** bỏ qua bước khử trùng lặp `(ticker, time)` hoặc để lọt giá trị `Null`/`NaN`/`Inf` xuống tầng Silver, Gold hoặc Serving.
5. **Branch Naming Violation:** **TUYỆT ĐỐI KHÔNG** code hoặc commit trực tiếp trên nhánh `main`, hay đặt tên nhánh sai cấu trúc `[chức năng]/BDP26_[Task ID]_[tên-ngắn]`.

---

# PHẦN II. ARCHITECTURE & DATA CONTRACTS (KIẾN TRÚC & HỢP ĐỒNG DỮ LIỆU)

## 4. Architectural Topology & Execution DAG (Sơ đồ Luồng Thực thi)

```mermaid
flowchart TD
    subgraph Source["1. Nguồn & Thu thập (Local Host / Docker)"]
        VCI["vnstock API (source='VCI', 30 mã VN30)"]
        ING["src/bronze/ingestion.py\n(run_ingestion, rate-limit 3.5-5.5s)"]
        SNAP["data/bronze/vn30_stock_data.csv\n(43.948 bản ghi OHLCV)"]
        VCI --> ING --> SNAP
    end

    subgraph BigData["2. Cụm Xử lý Phân tán (Docker Network: datalake_net)"]
        BOOT["src/bronze/bootstrap_hdfs.py\n(bootstrap_to_hdfs)"]
        BRZ["HDFS Bronze (CSV)\n/stock-portfolio/bronze/vn30_stock_data"]
        PROC["src/silver/processing.py\n(prepare_silver_dataframe: dedup + 1.475 grid + ffill)"]
        SLV["HDFS Silver (Parquet Snappy)\n/stock-portfolio/silver/vn30_silver_data"]
        ANA["src/gold/analytics.py\n(Window daily_return + MLlib RowMatrix 30x30)"]
        GLD["HDFS Gold (Parquet + CSV)\n/stock-portfolio/gold/*"]
        EXP["src/serving/export_gold_for_api.py\n(build_api_payloads + write_api_payloads)"]

        SNAP --> BOOT --> BRZ --> PROC --> SLV --> ANA --> GLD --> EXP
    end

    subgraph Serving["3. Tầng Phục vụ & Ứng dụng (Local Host - ADR-001)"]
        JSON["data/api/*.json\n(metadata, overview, tickers, covariance)"]
        API["FastAPI Backend (:8000)\nbackend/app/main.py (6 HTTP Endpoints)"]
        UI["React + Vite Dashboard (:5173)\nfrontend/src/pages/*"]

        EXP -->|"Volume ../:/home/jovyan/work"| JSON
        JSON -->|"ExportRepository (Local Read-Only)"| API
        API -->|"REST JSON (< 50ms p95)"| UI
    end

    subgraph Ops["4. Giám sát, CI/CD & Hệ thống Bằng chứng"]
        ORCH["src/monitoring/discord_notifier.py\n(start_pipeline)"]
        MON["src/monitoring/system_health_check.py\n(Poll GET /health mỗi 15s)"]
        DISC["Discord Webhooks\n(DATA_WEBHOOK_URL / HEALTH_WEBHOOK_URL)"]
        DOCS["docs/ (Evidence-First)\ndaily-logs/ | bug-fixes/ | reports/"]

        ORCH -.-> BOOT
        ORCH -.-> PROC
        ORCH -.-> ANA
        ORCH -.-> DISC
        API -.-> MON -.-> DISC
    end
```

---

## 5. Global Pipeline Contracts & Schemas (PySpark & Pydantic Contracts)

### 5.1. Hợp đồng Schema PySpark — Bronze & Silver (`src/core/pipeline_schema.py` & `src/bronze/ingestion.py`)

```python
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

VN30_TICKERS = [
    "ACB", "BCM", "BID", "BVH", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG",
    "MBB", "MSN", "MWG", "PLX", "POW", "SAB", "SHB", "SSB", "SSI", "STB",
    "TCB", "TPB", "VCB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VRE",
]

# Hợp đồng tầng Bronze (CSV đầu vào)
BRONZE_SCHEMA = StructType(
    [
        StructField("time", StringType(), True),
        StructField("open", DoubleType(), True),
        StructField("high", DoubleType(), True),
        StructField("low", DoubleType(), True),
        StructField("close", DoubleType(), True),
        StructField("volume", LongType(), True),
        StructField("symbol", StringType(), True),
    ]
)

# Hợp đồng cột tầng Silver (Parquet sau chuẩn hóa: time=DateType, open/high/low/close=DoubleType, volume=LongType)
SILVER_COLUMNS = ["time", "ticker", "open", "high", "low", "close", "volume"]
```

### 5.2. Hợp đồng Dữ liệu Tầng Gold (`src/gold/analytics.py` & `src/core/pipeline_config.py`)

| Bảng Gold (HDFS) | Định dạng | Các cột Hợp đồng (Schema Contract) |
| :--- | :--- | :--- |
| `vn30_daily_returns` | Parquet | `time` (date), `ticker` (string), `open`, `high`, `low`, `close` (double), `volume` (long), `daily_return` (double, làm tròn 4 chữ số thập phân) |
| `vn30_ticker_monthly_summary` | Parquet | `ticker` (string), `year` (int), `month` (int), `avg_close_price` (double), `monthly_volatility_range` (double), `avg_daily_return` (double), `total_volume` (long) |
| `vn30_market_daily_summary` | Parquet | `time` (date), `avg_close_price` (double), `total_volume` (long), `avg_daily_return` (double), `ticker_count` (long) |
| `vn30_covariance_matrix` | CSV (`coalesce(1)`) | `ticker` (string) + 30 cột mã cổ phiếu VN30 (`ACB`..`VRE`, giá trị `double` tính từ `RowMatrix.computeCovariance()`) |

### 5.3. Hợp đồng API & Pydantic Schemas (`backend/app/schemas/` & `backend/app/api/`)

**Danh sách 6 HTTP Endpoints chính thức (`FastAPI :8000`):**

| Method | Endpoint | Response Model | Status Codes | Router File |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | `HealthResponse` | `200`, `503` | `backend/app/api/health.py` |
| `GET` | `/api/v1/meta` | `MetadataResponse` | `200`, `503` | `backend/app/api/health.py` |
| `GET` | `/api/v1/overview` | `OverviewResponse` | `200`, `503` | `backend/app/api/overview.py` |
| `GET` | `/api/v1/tickers` | `list[TickerListItem]` | `200`, `503` | `backend/app/api/ticker.py` |
| `GET` | `/api/v1/tickers/{ticker}` | `TickerDetailResponse` | `200`, `404`, `503` | `backend/app/api/ticker.py` |
| `GET` | `/api/v1/covariance` | `CovarianceResponse` | `200`, `404`, `503` | `backend/app/api/covariance.py` |

**Hợp đồng Pydantic cốt lõi (`backend/app/schemas/*.py`) và Nghiệm thu Pipeline:**

```python
from typing import Literal, Optional
from pydantic import BaseModel

class DateRange(BaseModel):
    start: Optional[str] = None
    end: Optional[str] = None

class DatasetIndex(BaseModel):
    overview: str
    tickers: str
    covariance: str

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

class MarketSnapshot(BaseModel):
    time: str
    avg_close_price: float
    total_volume: int
    avg_daily_return: float
    ticker_count: int

class OverviewResponse(BaseModel):
    latest_snapshot: Optional[MarketSnapshot] = None
    series: list[MarketSnapshot]

class TickerDetailResponse(BaseModel):
    ticker: str
    date_range: DateRange
    monthly_summary: list["MonthlySummaryPoint"]
    daily_returns: list["DailyReturnPoint"]

class CovarianceResponse(BaseModel):
    tickers: list[str]
    matrix: list[list[float]]

class PipelineExecutionContract(BaseModel):
    """Hợp đồng ghi nhận kết quả thực thi & nghiệm thu Pipeline BDP26."""
    task_id: str
    stage: Literal["bronze", "silver", "gold", "serving", "backend", "e2e"]
    records_processed: int
    null_ratio_silver: float
    dq_gates_passed: list[str]
    status: Literal["success", "failed"]
```

---

## 6. Component Responsibilities & Work Package Ownership Matrix

| Work Package | Task IDs (`BDP26_*`) | Phạm vi Kỹ thuật & Module Sở hữu | Thành viên Phụ trách Chính | Ranh giới Trách nhiệm |
| :--- | :--- | :--- | :--- | :--- |
| **`WP01`: Hạ tầng Docker, HDFS & Core Config** | `T0101` – `T0105` | `docker/docker-compose.yml`, `docker/Dockerfile`, `docker/hadoop.env`, `src/core/pipeline_config.py`, `src/core/pipeline_schema.py`, `src/core/spark_runtime.py` | **Trần Chí Vỹ** (Nhóm trưởng) | Quản lý cụm `namenode`, `datanode`, `jupyter-workspace` trên `datalake_net`; cấu hình URI HDFS và SparkSession chuẩn. |
| **`WP02`: Thu thập Bronze & Làm sạch Silver** | `T0201` – `T0205` | `src/bronze/ingestion.py`, `src/bronze/bootstrap_hdfs.py`, `src/silver/processing.py`, `notebooks/1_*.ipynb` – `2_*.ipynb` | **Nguyễn Thành Đạt** & **Nguyễn Tấn Duy** | Đảm bảo rate-limit `vnstock`, nạp CSV lên HDFS, thực thi `prepare_silver_dataframe()` (dedup, 1.475 grid, *forward-fill*, `volume=0`). |
| **`WP03`: Phân tích Gold & Ma trận Markowitz** | `T0301` – `T0305` | `src/gold/analytics.py`, `notebooks/3_*.ipynb` – `4_*.ipynb`, `src/serving/export_gold_for_api.py` | **Nguyễn Tấn Duy** | Tính `daily_return` theo Window, tổng hợp tháng/thị trường, tính ma trận hiệp phương sai $30 \times 30$ qua MLlib `RowMatrix` và xuất JSON `data/api/`. |
| **`WP04`: Backend FastAPI & Frontend Dashboard** | `T0401` – `T0405` | `backend/app/**`, `frontend/src/**` (`DashboardPage.tsx`, `TickerPage.tsx`, `client.ts`) | **Nguyễn Tấn Duy** & **Nguyễn Công Trí** | Bảo đảm `ADR-001` (Backend chỉ đọc JSON local `< 50 ms`), tuân thủ Pydantic contracts và trực quan hóa dữ liệu VN30 trên React/Vite. |
| **`WP05`: Observability, Kiểm thử & CI/CD** | `T0501` – `T0505` | `src/monitoring/discord_notifier.py`, `src/monitoring/system_health_check.py`, `src/core/utils.py`, `tests/**`, `.github/workflows/ci.yml`, `docs/**` | **Nguyễn Thành Đạt** & **Nguyễn Công Trí** | Duy trì Discord alerting, health polling 15s, 7 test suites `pytest`, pipeline CI/CD GitHub Actions và tài liệu/bằng chứng `docs/`. |

---

# PHẦN III. WORKFLOW, GIT & EVIDENCE INTEGRITY (QUY TRÌNH & BẰNG CHỨNG NGHIỆM THU)

## 7. Git Branching & Commit Conventions (Quy chuẩn Nhánh & Commit)

### 7.1. Quy chuẩn Đặt tên Nhánh Git
Mọi nhánh làm việc **bắt buộc** tách từ `main` (hoặc nhánh tích hợp được chỉ định) theo định dạng:
```text
[chức năng]/BDP26_[Task ID]_[tên-ngắn]
```
- **Tiền tố `[chức năng]` hợp lệ:** `feat`, `fix`, `refactor`, `test`, `docs`, `ci`.
- **Ví dụ hợp lệ của `BDP26`:**
  - `feat/BDP26_T0204_silver-grid-forward-fill`
  - `fix/BDP26_T0304_rowmatrix-covariance-nan`
  - `docs/BDP26_T0505_agents-constitution`
  - `ci/BDP26_T0503_pytest-flake8-workflow`

### 7.2. Quy chuẩn Commit Message
Tuân thủ Conventional Commits gắn mã nhiệm vụ `BDP26`:
```text
[BDP26_<Task ID>] <type>(<scope>): <mô tả ngắn gọn>
```
- **Ví dụ:**
  - `[BDP26_T0204] feat(silver): hoàn thiện mở rộng lưới 1475 phiên và nội suy forward-fill`
  - `[BDP26_T0303] feat(gold): tính ma trận hiệp phương sai 30x30 bằng MLlib RowMatrix`
  - `[BDP26_T0402] fix(backend): xử lý HTTP 503 khi data/api chưa sẵn sàng`

---

## 8. Mandatory Evidence Logging & File Naming Rules (Hệ thống Bằng chứng Bắt buộc)

Dự án áp dụng cơ chế **"Evidence-First"**: mọi hoạt động phát triển, sửa lỗi và nghiệm thu task đều phải để lại bằng chứng kiểm toán được trong **3 thư mục chuyên biệt của `docs/`**:

| Thư mục lưu trữ | Cấu trúc đặt tên file bắt buộc | Ví dụ cụ thể | Nội dung bắt buộc phải có trong file |
| :--- | :--- | :--- | :--- |
| **`docs/bug-fixes/`** | `[YYMMDD]_[HHMM]_[tên_vấn_đề_hoặc_module].md` | `docs/bug-fixes/261201_1915_silver_null_forward_fill.md` | 1. Triệu chứng lỗi & Traceback/Log.<br>2. Nguyên nhân gốc rễ (Root Cause).<br>3. Giải pháp & Code Diff.<br>4. Bằng chứng chạy lại `pytest` / pipeline PASS. |
| **`docs/daily-logs/`** | `[YYMMDD]_[HHMM].md` | `docs/daily-logs/261201_1930.md` | 1. Danh sách Task ID đã xử lý trong phiên.<br>2. Các tệp đã tạo mới/chỉnh sửa.<br>3. Quyết định kỹ thuật quan trọng.<br>4. Khó khăn/Blocker & kế hoạch tiếp theo. |
| **`docs/reports/`** | `[Task ID]_[YYMMDD]_[HHMM].md` | `docs/reports/T0304_261201_2000.md` | 1. Thông tin Task ID, người thực hiện, nhánh Git.<br>2. Bảng đối chiếu Tiêu chí hoàn thành (DoD) & DQ SLAs.<br>3. Log chạy kiểm thử (`pytest`, `flake8`) chứng minh đầu ra.<br>4. Danh sách artifact/module bàn giao. |

---

## 9. Repository Structure, Access Permissions & `.gitignore` Policy

### 9.1. Cây Thư mục Thực tế & Ma trận Phân quyền Agent

```text
vn30-quant-data-pipeline/ (`BigData_PJ`)
├── AGENTS.md                           [SUPREME CONSTITUTION] [PROTECTED - Hỏi trước khi sửa]
├── .gitignore                          [PROTECTED - Bảo vệ docs/ và chặn data nặng/secrets]
├── .env.example                        [READ-ONLY] Mẫu biến môi trường (không chứa secret thật)
├── .github/workflows/ci.yml            [PROTECTED] GitHub Actions CI (flake8, py_compile, pytest)
├── CHANGELOG.md                        [READ & WRITE] Nhật ký thay đổi dự án
├── CONTRIBUTING.md                     [READ-ONLY] Hướng dẫn đóng góp
├── LICENSE                             [READ-ONLY]
├── README.md                           [READ & WRITE] Tài liệu tổng quan C1-C4
├── requirements.txt                    [PROTECTED - Hỏi trước khi thêm thư viện]
├── backend/                            [READ & WRITE] FastAPI Serving (:8000) - Tuân thủ ADR-001
│   ├── requirements.txt                [PROTECTED - Hỏi trước khi thêm thư viện]
│   └── app/
│       ├── main.py                     [READ & WRITE] Entrypoint FastAPI + CORS
│       ├── core/config.py              [PROTECTED] Cấu hình DATA_API_ROOT & API_V1_PREFIX
│       ├── api/                        [READ & WRITE] health.py, overview.py, ticker.py, covariance.py
│       ├── repositories/export_repository.py [PROTECTED] Chỉ đọc JSON local, từ chối URI ://
│       ├── schemas/                    [PROTECTED - Hỏi trước khi đổi contract] common, overview, ticker, covariance
│       └── services/                   [READ & WRITE] metadata, overview, ticker, covariance services
├── data/                               [WRITE-ONLY cho Pipeline/Exporter - Gitignored trừ .gitkeep]
│   ├── bronze/                         [WRITE-ONLY] vn30_stock_data.csv, mock_vn30.csv, .gitkeep
│   ├── silver/                         [WRITE-ONLY] vn30_cleaned.parquet/, .gitkeep
│   ├── gold/                           [WRITE-ONLY] *.parquet, vn30_covariance_matrix.csv, .gitkeep
│   └── api/                            [WRITE-ONLY cho Exporter / READ-ONLY cho Backend]
│       ├── metadata.json               [GENERATED]
│       ├── overview/market_daily_summary.json [GENERATED]
│       ├── tickers/list.json, <TICKER>.json   [GENERATED]
│       └── covariance/matrix.json      [GENERATED]
├── docker/                             [PROTECTED - Hỏi trước khi đổi hạ tầng]
│   ├── docker-compose.yml              namenode, datanode, jupyter-workspace (datalake_net)
│   ├── Dockerfile                      jupyter/pyspark-notebook:spark-3.2.1
│   └── hadoop.env                      Cấu hình fs.defaultFS & WebHDFS
├── docs/                               [READ & WRITE - Luôn được Git theo dõi]
│   ├── architecture.md                 [READ-ONLY / Cập nhật khi đổi kiến trúc]
│   ├── data-dictionary.md              [READ-ONLY / Cập nhật khi đổi schema]
│   ├── api-reference.md                [READ-ONLY / Cập nhật khi đổi API]
│   ├── observability-and-ci.md         [READ-ONLY]
│   ├── run-pipeline-guide.md           [READ-ONLY]
│   ├── project_charter/                [READ-ONLY] Hồ sơ điều lệ & quản lý BDP26 (.xlsx)
│   ├── References/                     [READ-ONLY] Tài liệu tham khảo Big Data, Spark, MPT
│   ├── Thesis/                         [READ-ONLY] Báo cáo & tài liệu học phần
│   ├── bug-fixes/                      [MANDATORY WRITE] Biên bản xử lý sự cố
│   ├── daily-logs/                     [MANDATORY WRITE] Nhật ký phiên làm việc
│   └── reports/                        [MANDATORY WRITE] Biên bản nghiệm thu Task ID
├── frontend/                           [READ & WRITE] React 18 + TypeScript + Vite (:5173)
│   ├── package.json                    [PROTECTED - Hỏi trước khi thêm thư viện]
│   └── src/                            api/client.ts, types/api.ts, formatters.ts, pages/*
├── notebooks/                          [READ & WRITE] 1_walking_skeleton .. 4_gold_covariance_matrix.ipynb
├── outputs/                            [WRITE-ONLY] .gitkeep
├── scripts/                            [READ & WRITE] .gitkeep
├── src/                                [READ & WRITE] Mã nguồn Data Pipeline chuẩn package
│   ├── core/                           pipeline_config.py, pipeline_schema.py [PROTECTED], spark_runtime.py, utils.py
│   ├── bronze/                         ingestion.py, bootstrap_hdfs.py
│   ├── silver/                         processing.py
│   ├── gold/                           analytics.py
│   ├── serving/                        export_gold_for_api.py
│   └── monitoring/                     discord_notifier.py, system_health_check.py
└── tests/                              [READ & WRITE] Bộ kiểm thử tự động pytest
    ├── conftest.py                     Fixture Spark local[1]
    ├── pipeline/                       5 test suites (config, bootstrap, processing, analytics, export)
    └── backend/                        2 test suites (export_repository, backend_api)
```

### 9.2. Chính sách `.gitignore` Bảo vệ Kho Mã nguồn
- **Bắt buộc chặn:** Toàn bộ dữ liệu lớn trong `data/bronze/*`, `data/silver/*`, `data/gold/*`, `data/api/**/*.json`, tệp `*.csv`, `*.parquet`, `*.snappy`, `.env`, `frontend/node_modules/`, `frontend/dist/`, `__pycache__/`, `.venv/`, `.pytest_tmp/`.
- **Bắt buộc cho phép theo dõi:** Giữ lại cấu trúc thư mục qua `.gitkeep` (`!data/**/.gitkeep`) và **luôn cho phép Git theo dõi toàn bộ hệ thống tài liệu & bằng chứng `docs/`**:
  ```gitignore
  !docs/
  !docs/**/*.md
  !docs/**/.gitkeep
  ```

---

## 10. Standard Execution Commands & Completion Checklist

### 10.1. Lệnh Thực thi Chuẩn (PowerShell / Docker / Host)

```powershell
# 1. Khởi động cụm Docker HDFS & PySpark
docker compose -f docker/docker-compose.yml up -d --build
docker compose -f docker/docker-compose.yml ps

# 2. (Tùy chọn) Thu thập lại dữ liệu Bronze từ vnstock (cần xóa/đổi tên file cũ nếu muốn tải mới)
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/bronze/ingestion.py --start 2020-01-01 --end 2025-11-30

# 3. Chạy Pipeline E2E (Bronze -> Silver -> Gold) qua Orchestrator kèm cảnh báo Discord
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/monitoring/discord_notifier.py

# 4. Kết xuất Gold từ HDFS sang Serving JSON (data/api/)
docker compose -f docker/docker-compose.yml exec jupyter bash -lc "export PYTHONPATH=/home/jovyan/work && python /home/jovyan/work/src/serving/export_gold_for_api.py"

# 5. Khởi chạy Backend FastAPI (:8000) & Frontend Vite (:5173) trên Local Host
python -m uvicorn backend.app.main:app --host localhost --port 8000 --reload
cd frontend; npm run dev

# 6. Chạy Bot giám sát Health Check API (15s/lần)
python -m src.monitoring.system_health_check

# 7. Kiểm tra chất lượng mã nguồn & chạy toàn bộ bộ kiểm thử (CI Gates)
flake8 src/ --count --select=E9,F63,F7,F82 --show-source --statistics
python -m py_compile src/monitoring/discord_notifier.py src/monitoring/system_health_check.py src/serving/export_gold_for_api.py
$env:PYTHONPATH="."; pytest -v --tb=short
```

### 10.2. Checklist Tự kiểm tra 5 Bước Bắt buộc trước khi Báo cáo Hoàn thành
Trước khi kết thúc phiên làm việc hoặc báo cáo hoàn thành bất kỳ yêu cầu nào, AI Coding Agent **bắt buộc** xác nhận đủ 5 bước:
1. **[ ] Tuân thủ Phạm vi & Ranh giới 3 Tầng:** Không vi phạm Red Lines (`ADR-001`, không lộ secret/data nặng, không sửa schema ngoài phạm vi).
2. **[ ] Khớp Hợp đồng Dữ liệu:** Kiểm tra đầu ra khớp `BRONZE_SCHEMA`, `SILVER_COLUMNS`, các bảng Gold và Pydantic schemas tại `backend/app/schemas/`.
3. **[ ] Đạt Cổng Kiểm thử & Lint:** Đã chạy `flake8 src/`, `py_compile` và `pytest -v --tb=short` (hoặc nêu rõ phạm vi kiểm thử đã chạy) và đạt trạng thái PASS.
4. **[ ] Ghi nhận Bằng chứng (`Evidence-First`):** Đã tạo hoặc cập nhật biên bản tương ứng trong `docs/daily-logs/`, `docs/bug-fixes/` hoặc `docs/reports/` theo đúng quy tắc đặt tên tại Mục 8.
5. **[ ] Xác minh Git Cleanliness:** Đảm bảo không stage tệp `.env`, dữ liệu nặng trong `data/` hay cache tạm vào Git.

