# VN30 Distributed Stock Data Pipeline — Medallion Architecture (BDP26)

> Hệ thống thu thập, làm sạch và phân tích định lượng dữ liệu chứng khoán rổ VN30 theo kiến trúc **Medallion (Bronze → Silver → Gold → Serving)** trên nền tảng **Apache Spark & Hadoop HDFS**, phục vụ bài toán tối ưu hóa danh mục **Markowitz** với độ trễ đọc API `< 50 ms` (p95) và giám sát vận hành thời gian thực qua **Discord Webhook**.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Apache Spark](https://img.shields.io/badge/Apache%20Spark-3.2.1-E25A1C?logo=apachespark&logoColor=white)](https://spark.apache.org/)
[![Hadoop HDFS](https://img.shields.io/badge/Hadoop%20HDFS-3.2.1-66CCFF?logo=apachehadoop&logoColor=black)](https://hadoop.apache.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React + TypeScript](https://img.shields.io/badge/React%2018-TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![GitHub Actions CI](https://github.com/Duy-DS/BigData_PJ/actions/workflows/ci.yml/badge.svg)](https://github.com/Duy-DS/BigData_PJ/actions/workflows/ci.yml)

<!-- TODO: Bổ sung ảnh chụp tổng quan Dashboard vào assets/dashboard-overview.png -->

> **Bản đồ Tri thức & Kiến trúc Sống động:** Xem [docs/KNOWLEDGE_MAP.md](docs/KNOWLEDGE_MAP.md) để nắm toàn bộ sơ đồ luồng dữ liệu tương tác, lộ trình đọc hiểu 15 phút và cây tri thức 3 cấp của dự án **BDP26**.

---

## 1. C1 — System Context (Bối cảnh Hệ thống & Bài toán Big Data)

### Bài toán & Tư duy Big Data (4Vs & Markowitz)
Trong phân tích định lượng và tối ưu hóa danh mục đầu tư theo lý thuyết **Markowitz**, việc tính toán chuỗi tỷ suất sinh lời và ma trận hiệp phương sai đa tài sản trên tập dữ liệu lịch sử nhiều năm dễ gặp nút thắt bộ nhớ cục bộ (**Pandas OOM**) khi số lượng mã cổ phiếu, độ dài chuỗi thời gian hoặc tần suất dữ liệu tăng lên. Hệ thống **BDP26** giải quyết bài toán này dựa trên mô hình **4Vs**:

- **Volume:** Xử lý **43.948 bản ghi OHLCV thô** của **30 mã cổ phiếu VN30** giai đoạn `02/01/2020 – 28/11/2025`, chuẩn hóa thành **1.475 phiên/mã**, **43.946 điểm lợi suất ngày** và **2.116 bản ghi tổng hợp tháng**.
- **Variety:** Chuẩn hóa xuyên suốt qua các định dạng lưu trữ tối ưu cho từng tầng: `CSV` (Bronze thô) → `Parquet` nén Snappy (Silver & Gold phân tích) → `JSON` (Serving API).
- **Veracity:** Xử lý triệt để dữ liệu khuyết thiếu và trùng lặp theo khóa `(ticker, time)`, mở rộng lưới ngày giao dịch chuẩn hóa 1.475 phiên/mã với nội suy *forward-fill* cho giá OHLC và gán `volume = 0` cho ngày nghỉ/khuyết thiếu, đạt **0% Null** ở tầng Silver.
- **Velocity & Observability:** Thu thập dữ liệu có kiểm soát rate-limit (`3.5 – 5.5s`/request), điều phối pipeline tập trung kèm cảnh báo trạng thái tức thời và giám sát sức khỏe API liên tục qua **Discord Webhook**.

### Sơ đồ Kiến trúc C1 — System Context

```mermaid
flowchart TB
    USER["👤 Nhà đầu tư / Chuyên viên Phân tích Định lượng\n(Xem tổng quan thị trường, chi tiết 30 mã & ma trận hiệp phương sai)"]
    VNSTOCK["🌐 Nguồn dữ liệu bên ngoài\nvnstock API (source='VCI')"]
    SYSTEM["⚙️ VN30 Distributed Stock Data Pipeline (BDP26)\nThu thập, xử lý phân tán Medallion trên Spark/HDFS\nvà phục vụ Analytics Dashboard"]
    DISCORD["🔔 Hệ thống Giám sát bên ngoài\nDiscord Webhook (DATA_WEBHOOK_URL & HEALTH_WEBHOOK_URL)"]

    VNSTOCK -->|"Dữ liệu lịch sử OHLCV\n30 mã VN30 (2020–2025)"| SYSTEM
    USER -->|"Truy cập Dashboard (HTTP :5173)\n& REST API (HTTP :8000)"| SYSTEM
    SYSTEM -->|"Cảnh báo trạng thái ETL\n& Health Check mỗi 15s"| DISCORD
```

---

## 2. C2 — Containers (Kiến trúc Hạ tầng & Các khối Dịch vụ)

### Mô hình Triển khai Lai (Hybrid Deployment) & Quyết định Kiến trúc `ADR-001`
Hệ thống vận hành theo mô hình lai: cụm lưu trữ và xử lý phân tán chạy trong **Docker Network (`datalake_net`)**, trong khi tầng phục vụ ứng dụng web chạy trực tiếp trên **Local Host**.

> **Architectural Decision Record (`ADR-001`) — Tách biệt Materialized JSON Serving khỏi HDFS/Spark:**  
> Thay vì để FastAPI khởi tạo `SparkSession` và truy vấn trực tiếp `hdfs://namenode:9000` theo từng HTTP request (gây độ trễ nhiều giây cho JVM startup và phụ thuộc hostname nội bộ Docker), pipeline sử dụng `src/serving/export_gold_for_api.py` để kết xuất các bảng Gold thành bộ tệp JSON tĩnh tại `data/api/*.json`. Lớp `ExportRepository` của FastAPI chỉ đọc JSON cục bộ (chủ động từ chối URI chứa `://`), giúp đạt độ trễ đọc API **`< 50 ms` (p95)** và tách biệt hoàn toàn ranh giới hạ tầng Big Data với Web App.

### Sơ đồ Kiến trúc C2 — Containers

```mermaid
flowchart LR
    subgraph DockerNet["Docker Network: datalake_net (bridge)"]
        NN["Hadoop NameNode\n(bde2020/hadoop-namenode)\n:9870 (UI) / :9000 (IPC)"]
        DN["Hadoop DataNode\n(bde2020/hadoop-datanode)"]
        JUP["PySpark + Jupyter Container\n(jupyter-workspace :8888)\nChạy Bronze / Silver / Gold / Serving"]
        JUP <-->|"HDFS IPC :9000"| NN
        NN <--> DN
    end

    subgraph LocalHost["Local Host / Application Tier"]
        JSON[("Materialized JSON Store\ndata/api/*.json")]
        API["FastAPI Backend\n(backend/app/main.py :8000)"]
        UI["React + Vite Dashboard\n(frontend/ :5173)"]
        MON["Health Monitor Daemon\n(src/monitoring/system_health_check.py)"]

        JUP -->|"Volume Mount\n../:/home/jovyan/work"| JSON
        JSON -->|"Read-only JSON"| API
        API <-->|"REST JSON"| UI
        MON -->|"GET /health mỗi 15s"| API
    end
```

### Danh sách Dịch vụ & Cổng mạng

| Dịch vụ / Container | Định nghĩa trong | Cổng mạng | Vai trò chính |
| :--- | :--- | :--- | :--- |
| `namenode` | [docker/docker-compose.yml](docker/docker-compose.yml) | `9870`, `9000` | Quản lý metadata HDFS (`CLUSTER_NAME=stock_cluster`), Web UI và cổng IPC. |
| `datanode` | [docker/docker-compose.yml](docker/docker-compose.yml) | Nội bộ `datalake_net` | Lưu trữ phân tán các block dữ liệu Bronze, Silver, Gold trên HDFS. |
| `jupyter-workspace` | [docker/docker-compose.yml](docker/docker-compose.yml) | `8888` | Môi trường PySpark 3.2.1 thực thi ETL, `RowMatrix` và exporter JSON. |
| `backend` (FastAPI) | [backend/app/main.py](backend/app/main.py) | `8000` | Phục vụ REST API chỉ đọc từ `data/api/` với Swagger UI tại `/docs`. |
| `frontend` (Vite) | [frontend/vite.config.ts](frontend/vite.config.ts) | `5173` | Giao diện phân tích VN30 (`DashboardPage`, `TickerPage`) bằng React + TypeScript. |

---

## 3. C3 — Components (Chi tiết Pipeline Medallion & Data Quality SLAs)

### Đặc tả các Phân hệ & Cam kết Chất lượng Dữ liệu

| Tầng / Phân hệ | Module thực thi | Định dạng & Đường dẫn đích | Logic xử lý & Data Quality SLA |
| :--- | :--- | :--- | :--- |
| **Bronze** | [src/bronze/ingestion.py](src/bronze/ingestion.py)<br>[src/bronze/bootstrap_hdfs.py](src/bronze/bootstrap_hdfs.py) | Local CSV: `data/bronze/vn30_stock_data.csv`<br>HDFS CSV: `/stock-portfolio/bronze/vn30_stock_data` | Thu thập 30 mã VN30 từ `vnstock` (`VCI`) với cơ chế cache & rate-limit (`3.5–5.5s`); nạp lên HDFS theo `BRONZE_SCHEMA`. |
| **Silver** | [src/silver/processing.py](src/silver/processing.py) | HDFS Parquet (Snappy):<br>`/stock-portfolio/silver/vn30_silver_data` | Chuẩn hóa cột (`symbol` → `ticker`), ép kiểu, khử trùng lặp `(ticker, time)`, mở rộng lưới `1.475` phiên/mã, *forward-fill* giá OHLC, gán `volume = 0` ngày nghỉ (**0% Null**). |
| **Gold** | [src/gold/analytics.py](src/gold/analytics.py) | HDFS Parquet & CSV:<br>`/stock-portfolio/gold/*` | Tính `daily_return` bằng Window `lag(close, 1)`, tổng hợp `vn30_ticker_monthly_summary` & `vn30_market_daily_summary`, tính ma trận hiệp phương sai $30 \times 30$ bằng MLlib `RowMatrix`. |
| **Serving** | [src/serving/export_gold_for_api.py](src/serving/export_gold_for_api.py) | Local JSON:<br>`data/api/*.json` | Kết xuất 5 nhóm JSON (`metadata`, `overview`, `tickers/list`, `tickers/<TICKER>`, `covariance/matrix`) và tự động dọn tệp JSON cũ (`_prune_stale_json_files`). |
| **Monitoring** | [src/monitoring/discord_notifier.py](src/monitoring/discord_notifier.py)<br>[src/monitoring/system_health_check.py](src/monitoring/system_health_check.py) | Discord Webhook<br>(`DATA_WEBHOOK_URL`, `HEALTH_WEBHOOK_URL`) | Điều phối tuần tự 3 bước ETL kèm cảnh báo thành công/lỗi HDFS; polling `GET /health` mỗi **15 giây** và cảnh báo theo chuyển đổi trạng thái. |

### Sơ đồ Kiến trúc C3 — Components

```mermaid
flowchart LR
    ING["src/bronze/ingestion.py"] --> BOOT["src/bronze/bootstrap_hdfs.py"]
    BOOT --> PROC["src/silver/processing.py"]
    PROC --> ANA["src/gold/analytics.py"]
    ANA --> EXP["src/serving/export_gold_for_api.py"]

    ORCH["src/monitoring/discord_notifier.py"] -.->|"Điều phối 3 bước"| BOOT
    ORCH -.-> PROC
    ORCH -.-> ANA
    ORCH -.-> UTILS["src/core/utils.py"]

    EXP -->|"5 nhóm JSON"| REPO["backend/app/repositories/export_repository.py"]
    REPO --> SVC["backend/app/services/*"]
    SVC --> API["backend/app/api/*"]
    HEALTH["src/monitoring/system_health_check.py"] -.->|"Poll /health (15s)"| API
```

---

## 4. C4 — Code, Worktree & Triển khai (Implementation & Operations)

### Cấu trúc Thư mục (Worktree) Thực tế

```text
BigData_PJ_v2/
├── .github/workflows/ci.yml        # GitHub Actions CI: flake8, py_compile, pytest & Discord notify
├── assets/                         # Tài nguyên hình ảnh minh họa cho tài liệu & README
├── backend/                        # FastAPI Backend (Router -> Service -> Repository)
│   ├── app/
│   │   ├── api/                    # 4 routers: health.py, overview.py, ticker.py, covariance.py
│   │   ├── core/config.py          # Cấu hình APP_NAME, API_V1_PREFIX, đường dẫn data/api
│   │   ├── repositories/           # ExportRepository (chỉ đọc JSON cục bộ)
│   │   ├── schemas/                # Pydantic schemas cho request/response
│   │   ├── services/               # Logic đọc & lọc dữ liệu (Metadata, Overview, Ticker, Covariance)
│   │   └── main.py                 # Entrypoint FastAPI + CORSMiddleware
│   └── requirements.txt
├── data/                           # Kho lưu trữ cục bộ (dữ liệu lớn được ignore qua .gitignore)
│   ├── bronze/                     # Snapshot thô vn30_stock_data.csv
│   ├── silver/                     # Dữ liệu Parquet tầng Silver cục bộ (nếu xuất)
│   ├── gold/                       # Dữ liệu Gold cục bộ (nếu xuất)
│   └── api/                        # Serving JSON cho Backend (metadata, overview, tickers, covariance)
├── docker/                         # Hạ tầng cụm Big Data
│   ├── docker-compose.yml          # Định nghĩa namenode, datanode, jupyter-workspace (datalake_net)
│   ├── Dockerfile                  # Image jupyter/pyspark-notebook:spark-3.2.1 + dependencies
│   └── hadoop.env                  # Cấu hình fs.defaultFS & WebHDFS
├── docs/                           # Bộ tài liệu đặc tả kỹ thuật chuẩn dự án BDP26
│   ├── project_charter/            # Thư mục lưu hồ sơ điều lệ dự án
│   ├── References/                 # Tài liệu tham khảo Big Data, Hadoop, Spark, MPT
│   ├── Thesis/                     # Báo cáo & tài liệu học phần
│   ├── architecture.md             # Đặc tả Kiến trúc & ADR-001
│   ├── data-dictionary.md          # Từ điển dữ liệu & đặc tả ETL Medallion
│   ├── api-reference.md            # Đặc tả REST API & Pydantic schemas
│   ├── observability-and-ci.md     # Giám sát Discord, Testing Matrix & CI/CD
│   └── run-pipeline-guide.md       # Hướng dẫn vận hành End-to-End
├── frontend/                       # React 18 + TypeScript + Vite Dashboard (:5173)
│   └── src/                        # api/client.ts, types/api.ts, formatters.ts, pages/*
├── notebooks/                      # 4 Jupyter Notebooks thử nghiệm ban đầu + README.md
├── src/                            # Mã nguồn Data Pipeline chuẩn package Python
│   ├── core/                       # pipeline_config.py, pipeline_schema.py, spark_runtime.py, utils.py
│   ├── bronze/                     # ingestion.py, bootstrap_hdfs.py
│   ├── silver/                     # processing.py
│   ├── gold/                       # analytics.py
│   ├── serving/                    # export_gold_for_api.py
│   └── monitoring/                 # discord_notifier.py, system_health_check.py
├── tests/                          # Bộ kiểm thử tự động pytest
│   ├── conftest.py                 # Fixture Spark local[1]
│   ├── pipeline/                   # 5 test suites cho config, bronze, silver, gold, serving
│   └── backend/                    # 2 test suites cho ExportRepository & FastAPI endpoints
├── .env.example                    # Mẫu biến môi trường (Discord Webhooks, HDFS, Spark)
├── CHANGELOG.md                    # Nhật ký thay đổi dự án
└── requirements.txt                # Dependencies tổng hợp cho Pipeline & CI
```

### Hướng dẫn Triển khai Nhanh (Quickstart với Docker Compose Profiles & Makefile)

1. **Cấu hình môi trường:**
   ```powershell
   Copy-Item .env.example .env
   ```
   *(Cập nhật `DATA_WEBHOOK_URL` và `HEALTH_WEBHOOK_URL` trong `.env` nếu muốn nhận thông báo Discord).*

2. **Khởi chạy nhanh tầng Web (Backend `:8000` + Frontend `:5173`, không tốn RAM cho Hadoop/Spark):**
   ```powershell
   make up-web
   # Hoặc: docker compose -f docker/docker-compose.yml --profile web up -d --build
   ```

3. **Khởi chạy cụm Pipeline (HDFS + Jupyter/Spark) hoặc Toàn bộ Stack (1-click):**
   ```powershell
   make up-pipeline   # Chỉ bật namenode, datanode, jupyter-workspace
   make up-all        # Bật toàn bộ cả pipeline + web
   make down          # Dừng và dọn sạch toàn bộ container/network/orphan listeners
   ```

4. **Chạy Pipeline Medallion (Bronze → Silver → Gold) & Export Serving JSON:**
   ```powershell
   docker compose -f docker/docker-compose.yml --profile pipeline exec jupyter python -m src.monitoring.discord_notifier
   docker compose -f docker/docker-compose.yml --profile pipeline exec jupyter python -m src.serving.export_gold_for_api
   ```

5. **Chế độ Fallback chạy trực tiếp trên Local Host (không qua Docker cho Web):**
   ```powershell
   # Terminal 1: Backend FastAPI
   python -m pip install -r backend\requirements.txt
   python -m uvicorn backend.app.main:app --host localhost --port 8000 --reload

   # Terminal 2: Frontend React + Vite
   cd frontend
   npm install
   npm run dev
   ```

6. **(Tùy chọn) Chạy Bot giám sát sức khỏe API:**
   ```powershell
   python -m src.monitoring.system_health_check
   ```

### Danh sách REST API Endpoints (`FastAPI :8000`)

| Method | Endpoint | Mô tả | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Trạng thái hoạt động API, `latest_data_date` và danh sách mã khả dụng | `200`, `503` |
| `GET` | `/api/v1/meta` | Metadata lần export, nguồn HDFS Gold và thống kê tổng số bản ghi | `200`, `503` |
| `GET` | `/api/v1/overview` | Snapshot phiên mới nhất và chuỗi thời gian bình quân toàn rổ VN30 | `200`, `503` |
| `GET` | `/api/v1/tickers` | Danh sách 30 mã VN30 kèm khoảng ngày và số điểm dữ liệu | `200`, `503` |
| `GET` | `/api/v1/tickers/{ticker}` | Chi tiết chuỗi `monthly_summary` và `daily_returns` của một mã | `200`, `404`, `503` |
| `GET` | `/api/v1/covariance` | Ma trận hiệp phương sai (hỗ trợ lọc theo query `?tickers=ACB,VCB`) | `200`, `404`, `503` |

### Kiểm thử & CI/CD
- **Kiểm thử tự động (`pytest`):** Chạy `pytest -v --tb=short` với 7 tệp kiểm thử nằm trong `tests/pipeline/` (5 tệp) và `tests/backend/` (2 tệp), sử dụng Spark `local[1]` và `FastAPI TestClient`.
- **CI/CD ([.github/workflows/ci.yml](.github/workflows/ci.yml)):** Tự động kích hoạt trên mọi nhánh khi `push` hoặc `pull_request` (Java 11 + Python 3.10): kiểm tra `flake8 src/`, biên dịch cú pháp `py_compile` cho 3 entrypoint chính, chạy toàn bộ `pytest -v --tb=short` và gửi kết quả về Discord qua `secrets.DISCORD_WEBHOOK_URL`.

---

## 5. Tài liệu Chuyên sâu & Ghi nhận Dự án

### Bản đồ Tài liệu (`docs/`)

| Tài liệu | Nội dung chính |
| :--- | :--- |
| [docs/KNOWLEDGE_MAP.md](docs/KNOWLEDGE_MAP.md) | Bản đồ Tri thức & Kiến trúc sống động (Mermaid Graph tương tác, Onboarding 15 phút, Cây tri thức 3 cấp & Ma trận kiểm thử). |
| [docs/architecture.md](docs/architecture.md) | Kiến trúc hệ thống End-to-End, Docker Compose, Hybrid Deployment và `ADR-001`. |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Schema chi tiết Bronze/Silver/Gold/Serving, quy tắc *forward-fill* và công thức `RowMatrix`. |
| [docs/api-reference.md](docs/api-reference.md) | Đặc tả chi tiết 6 HTTP Endpoints, Pydantic schemas, ví dụ JSON thực tế và mã lỗi. |
| [docs/observability-and-ci.md](docs/observability-and-ci.md) | Cơ chế Discord Webhook, máy trạng thái `/health`, ma trận kiểm thử và GitHub Actions CI. |
| [docs/run-pipeline-guide.md](docs/run-pipeline-guide.md) | Hướng dẫn vận hành từng bước trên Docker/Host và xử lý các lỗi thường gặp. |
| [CHANGELOG.md](CHANGELOG.md) | Lịch sử phát triển và các mốc điều chỉnh kỹ thuật của dự án. |

### Thông tin Học phần & Nhóm thực hiện
- **Đồ án học phần:** Dữ Liệu Lớn (Mã HP: `858017` — Năm 2026) — **Trường Đại học Sài Gòn (SGU)**
- **Giảng viên hướng dẫn:** TS. Vũ Ngọc Thanh Sang
- **Nhóm thực hiện:**

| Thành viên | Vai trò / Phụ trách |
| :--- | :--- |
| **Trần Chí Vỹ** | Nhóm trưởng — Điều phối dự án, hạ tầng Docker/HDFS & định hướng kiến trúc |
| **Nguyễn Tấn Duy** | Data Engineering — Pipeline PySpark Silver/Gold, Serving Exporter, Backend & Tài liệu đặc tả |
| **Nguyễn Thành Đạt** | Data Ingestion & Observability — Thu thập `vnstock`, Discord Alerting & CI/CD |
| **Nguyễn Công Trí** | Analytics & Frontend — Kiểm thử, trực quan hóa & hoàn thiện Dashboard |
