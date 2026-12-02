# Đặc tả Kiến trúc Hệ thống (System Architecture Specification)

Tài liệu này đặc tả kiến trúc kỹ thuật của hệ thống **VN30 Distributed Stock Data Pipeline (Medallion Architecture)** — đồ án học phần Dữ Liệu Lớn (Mã HP: `858017`, năm 2026) tại Trường Đại học Sài Gòn (SGU), GVHD: TS. Vũ Ngọc Thanh Sang.

---

## 1. Tổng quan bài toán & Mục tiêu kỹ thuật

### 1.1. Bối cảnh dữ liệu
- **Đối tượng dữ liệu:** 30 mã cổ phiếu thuộc rổ chỉ số VN30 (`ACB`, `BCM`, `BID`, `BVH`, `CTG`, `FPT`, `GAS`, `GVR`, `HDB`, `HPG`, `MBB`, `MSN`, `MWG`, `PLX`, `POW`, `SAB`, `SHB`, `SSB`, `SSI`, `STB`, `TCB`, `TPB`, `VCB`, `VHM`, `VIB`, `VIC`, `VJC`, `VNM`, `VPB`, `VRE`).
- **Quy mô tập dữ liệu hiện tại:**
  - Tập dữ liệu thô cục bộ ([vn30_stock_data.csv](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/data/bronze/vn30_stock_data.csv)) gồm **43.948 bản ghi** OHLCV trong giai đoạn `2020-01-02` đến `2025-11-28`.
  - Sau khi xử lý qua các tầng Medallion và tính tỷ suất sinh lời hàng ngày (`daily_return`), tầng phục vụ ghi nhận **43.946 điểm dữ liệu** (`daily_return_points`) trên **1.475 phiên giao dịch** (`2020-01-03` đến `2025-11-28`) và **2.116 bản ghi** tổng hợp theo tháng (`ticker_monthly_points`), theo thông tin trích xuất từ [metadata.json](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/data/api/metadata.json).

### 1.2. Mục tiêu kỹ thuật
- Xây dựng pipeline xử lý dữ liệu chứng khoán phân tán theo kiến trúc **Medallion (Bronze → Silver → Gold)** trên nền tảng **Apache Hadoop HDFS** và **Apache Spark (PySpark)**.
- Chuẩn hóa, khử trùng lặp, đồng bộ lưới ngày giao dịch và nội suy dữ liệu khuyết thiếu ở tầng Silver để đảm bảo tính toàn vẹn chuỗi thời gian.
- Tính toán phân tán các chỉ số định lượng ở tầng Gold, đặc biệt là **ma trận hiệp phương sai (`vn30_covariance_matrix`)** bằng `pyspark.mllib.linalg.distributed.RowMatrix`, giải quyết nút thắt bộ nhớ cục bộ khi mở rộng số lượng mã hoặc độ dài chuỗi thời gian cho bài toán tối ưu hóa danh mục Markowitz.
- Tách biệt tầng lưu trữ phân tán (HDFS) khỏi tầng phục vụ API (`data/api/*.json`) để Backend FastAPI và Frontend React/Vite vận hành độc lập với độ trễ thấp.

---

## 2. Sơ đồ Kiến trúc End-to-End

```mermaid
flowchart LR
    subgraph Source["1. Nguồn & Thu thập"]
        VCI["vnstock API (source='VCI')"]
        ING["src/bronze/ingestion.py"]
        SNAP["data/bronze/vn30_stock_data.csv\n(43,948 rows)"]
        VCI --> ING --> SNAP
    end

    subgraph DockerCluster["2. Cụm Big Data (Docker: datalake_net)"]
        BOOT["src/bronze/bootstrap_hdfs.py"]
        BRONZE["HDFS Bronze (CSV)\n/stock-portfolio/bronze/vn30_stock_data"]
        PROC["src/silver/processing.py\n(PySpark Silver Cleansing)"]
        SILVER["HDFS Silver (Parquet)\n/stock-portfolio/silver/vn30_silver_data"]
        ANA["src/gold/analytics.py\n(PySpark DataFrame + RowMatrix)"]
        GOLD["HDFS Gold (Parquet + CSV)\n/stock-portfolio/gold/*"]
        EXP["src/serving/export_gold_for_api.py"]

        SNAP --> BOOT --> BRONZE --> PROC --> SILVER --> ANA --> GOLD --> EXP
    end

    subgraph Serving["3. Tầng Phục vụ & Giao diện (Local Host)"]
        JSON["data/api/*.json\n(metadata, overview, tickers, covariance)"]
        API["FastAPI Backend\n(backend/app/main.py :8000)"]
        UI["React + Vite Dashboard\n(frontend/ :5173)"]
        MON["src/monitoring/system_health_check.py\n(Polling /health mỗi 15s)"]
        DISC["Discord Webhooks\n(DATA_WEBHOOK_URL / HEALTH_WEBHOOK_URL)"]

        EXP --> JSON --> API --> UI
        API -.-> MON -.-> DISC
    end

    ORCH["src/monitoring/discord_notifier.py\n(Orchestrator 3 bước)"] -.-> BOOT
    ORCH -.-> PROC
    ORCH -.-> ANA
    ORCH -.-> DISC
```

---

## 3. Hạ tầng Docker Compose & Mô hình Triển khai Lai

### 3.1. Cấu hình cụm Big Data trong Docker
Hạ tầng cụm HDFS và Spark được định nghĩa trong [docker/docker-compose.yml](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/docker-compose.yml), [docker/Dockerfile](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/Dockerfile) và [docker/hadoop.env](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/hadoop.env), kết nối qua mạng nội bộ `datalake_net` (`driver: bridge`):

| Service | Container Name | Image / Base | Cổng mở (Host:Container) | Vai trò & Cấu hình chính |
| :--- | :--- | :--- | :--- | :--- |
| `namenode` | `namenode` | `bde2020/hadoop-namenode:2.0.0-hadoop3.2.1-java8` | `9870:9870` (Web UI)<br>`9000:9000` (HDFS IPC) | Quản lý metadata hệ thống tệp phân tán (`CLUSTER_NAME=stock_cluster`), nạp cấu hình từ `docker/hadoop.env`. |
| `datanode` | `datanode` | `bde2020/hadoop-datanode:2.0.0-hadoop3.2.1-java8` | Nội bộ `datalake_net` | Lưu trữ các block dữ liệu HDFS; phụ thuộc `namenode` với điều kiện `SERVICE_PRECONDITION: "namenode:9870"`. |
| `jupyter` | `jupyter-workspace` | Build từ `docker/Dockerfile` (`jupyter/pyspark-notebook:spark-3.2.1`) | `8888:8888` (Jupyter Lab) | Môi trường thực thi PySpark (`pyspark==3.2.1`), mount toàn bộ repo vào `/home/jovyan/work`, nạp `.env` từ root (`env_file: ../.env`). |

Các biến môi trường cốt lõi của cụm:
- Trong [docker/hadoop.env](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/hadoop.env):
  - `CORE_CONF_fs_defaultFS=hdfs://namenode:9000`
  - `CORE_CONF_hadoop_http_staticuser_user=root`
  - `HDFS_CONF_dfs_webhdfs_enabled=true`
  - `HDFS_CONF_dfs_permissions_enabled=false`
- Trong [docker/docker-compose.yml](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/docker-compose.yml) (service `jupyter`):
  - `JUPYTER_ENABLE_LAB=yes`
  - `HDFS_BASE_URI=hdfs://namenode:9000`
  - `HDFS_PROJECT_ROOT=/stock-portfolio`
  - `SPARK_DRIVER_MEMORY=2g`

### 3.2. Mô hình Triển khai Lai (Hybrid Deployment)
Hệ thống áp dụng mô hình triển khai lai giữa **Docker** và **Local Host**:
1. **Trong Docker (`jupyter-workspace` + `namenode` + `datanode`):** Chạy toàn bộ các tác vụ cần phân giải hostname `namenode` và ghi/đọc HDFS (`bootstrap_hdfs.py`, `processing.py`, `analytics.py`, `discord_overall_nofi.py`, `export_gold_for_api.py`). Volume mapping `../:/home/jovyan/work` giúp file JSON do `export_gold_for_api.py` xuất ra tại `/home/jovyan/work/data/api` đồng bộ trực tiếp ra thư mục `data/api/` trên máy host.
2. **Trên Local Host (Windows/Linux):**
   - **Backend API:** Chạy `uvicorn backend.app.main:app` trên cổng `8000` (cấu hình trong [backend/app/main.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/main.py) và [backend/app/core/config.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/core/config.py)).
   - **Frontend Dashboard:** Chạy Vite dev server trên cổng `5173` (`host: "0.0.0.0"`, `port: 5173` trong [frontend/vite.config.ts](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/frontend/vite.config.ts)), gọi API qua `VITE_API_BASE_URL` (mặc định `http://localhost:8000` trong [frontend/src/api/client.ts](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/frontend/src/api/client.ts)).

### 3.3. Bộ Notebooks thử nghiệm (`notebooks/`)
Trước khi đóng gói thành các module Python trong `src/`, logic xử lý dữ liệu được phát triển và kiểm chứng qua 4 notebook trong thư mục `notebooks/`:
- [1_walking_skeleton.ipynb](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/notebooks/1_walking_skeleton.ipynb): Khởi tạo khung kết nối Spark (`findspark`) và kiểm tra luồng đọc/ghi cơ bản.
- [2_silver_cleansing.ipynb](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/notebooks/2_silver_cleansing.ipynb): Thử nghiệm chuẩn hóa kiểu dữ liệu `DateType` và làm sạch dữ liệu tầng Silver.
- [3_gold_feature_engineering.ipynb](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/notebooks/3_gold_feature_engineering.ipynb): Thử nghiệm công thức tính tỷ suất sinh lời hàng ngày $R_t = \frac{P_t - P_{t-1}}{P_{t-1}}$ và tổng hợp tầng Gold.
- [4_gold_covariance_matrix.ipynb](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/notebooks/4_gold_covariance_matrix.ipynb): Thử nghiệm tính độ lệch chuẩn và ma trận hiệp phương sai $\text{Cov}(X, Y)$ phục vụ bài toán danh mục đầu tư.

---

## 4. Quyết định Thiết kế Kiến trúc (Architectural Decision Records - ADR)

### ADR-001: Tách biệt Serving Layer (`data/api/*.json`) khỏi HDFS/Spark

- **Bối cảnh:** Backend API (FastAPI) phục vụ dữ liệu cho React Dashboard cần phản hồi nhanh các truy vấn HTTP (`GET /api/v1/overview`, `/api/v1/tickers/{ticker}`, `/api/v1/covariance`).
- **Quyết định:** Không để FastAPI kết nối trực tiếp tới `hdfs://namenode:9000` hay khởi tạo `SparkSession` theo từng request. Thay vào đó, sử dụng script [src/serving/export_gold_for_api.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/serving/export_gold_for_api.py) đọc các bảng Gold từ HDFS thông qua Spark và xuất ra bộ tệp JSON tĩnh có cấu trúc cố định tại `data/api/`. Lớp `ExportRepository` ([backend/app/repositories/export_repository.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/backend/app/repositories/export_repository.py)) chỉ đọc các tệp local này và chủ động từ chối mọi đường dẫn dạng URI chứa `://`.
- **Lý do & Lợi ích:**
  1. **Loại bỏ độ trễ khởi tạo JVM/Spark:** Mỗi lần dựng `SparkSession` và đọc Parquet từ HDFS mất nhiều giây, không phù hợp cho API tương tác web. Đọc JSON cục bộ giúp độ trễ phản hồi ở mức mili-giây.
  2. **Tách biệt ranh giới mạng Docker vs Host:** Container HDFS dùng hostname nội bộ `namenode` trong `datalake_net`, trong khi Backend/Frontend có thể chạy trực tiếp trên máy host Windows/Linux mà không cần cấu hình DNS hay Hadoop client (`winutils.exe`) cục bộ.
  3. **Tính ổn định & Dễ kiểm thử:** Tầng Serving trở thành hợp đồng dữ liệu (data contract) tường minh giữa Data Pipeline và Web App, cho phép kiểm thử toàn bộ Backend API bằng fixture JSON thông qua `TestClient` mà không cần dựng cụm HDFS.

---

## Tài liệu liên quan
- [Từ điển Dữ liệu & Đặc tả Luồng ETL Medallion](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/data-dictionary.md)
- [Đặc tả Giao tiếp Backend API (FastAPI Reference)](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/api-reference.md)
- [Đặc tả Giám sát Vận hành, Kiểm thử & CI/CD](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/observability-and-ci.md)
- [Hướng dẫn Triển khai & Vận hành End-to-End](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/run-pipeline-guide.md)

