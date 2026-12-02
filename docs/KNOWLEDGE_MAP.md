# Bản đồ Tri thức & Kiến trúc Sống động — `BDP26` (`KNOWLEDGE_MAP.md`)

> **Tài liệu điều hướng trung tâm** của hệ thống **VN30 Distributed Stock Data Pipeline — Medallion Architecture (`BDP26`)**.  
> Mọi tên tệp, hàm, class, schema, endpoint và liên kết tương đối dưới đây được đồng bộ 100% với worktree thực tế và tuân thủ [AGENTS.md](../AGENTS.md).

---

## Phần 1: Sơ đồ Mạng Nơ-ron Kiến trúc Tổng thể (Interactive Neural Knowledge Graph)

> Bấm trực tiếp vào từng khối trên sơ đồ (khi xem trên GitHub) để mở tệp mã nguồn hoặc cấu hình tương ứng.

```mermaid
flowchart LR
    subgraph Infra["1. Infra & Automation"]
        COMPOSE["docker-compose.yml (pipeline + web)"]
        DOCK_JUP["docker/Dockerfile (Spark 3.2.1)"]
        HADOOP_ENV["docker/hadoop.env"]
        MAKE["Makefile (up-web, up-pipeline, up-all, down)"]
        CI[".github/workflows/ci.yml (Python + Frontend CI)"]
        SCRIPTS["scripts/.gitkeep"]
    end

    subgraph CoreBronze["2. Core & Bronze Layer"]
        CFG["src/core/pipeline_config.py"]
        SCH["src/core/pipeline_schema.py"]
        SPK["src/core/spark_runtime.py"]
        ING["src/bronze/ingestion.py (vnstock VCI)"]
        BOOT["src/bronze/bootstrap_hdfs.py"]
    end

    subgraph SilverGold["3. Silver & Gold Quant Layer"]
        SLV["src/silver/processing.py (1.475 grid + ffill)"]
        GLD["src/gold/analytics.py (Window + RowMatrix)"]
        MKT["src/gold/markowitz_optimizer.py (SLSQP + Clustering)"]
    end

    subgraph ServingBoundary["4. Serving Layer — ADR-001 Boundary"]
        EXP["src/serving/export_gold_for_api.py (Atomic JSON)"]
        API_JSON["data/api/*.json (Static Read-Only Store)"]
    end

    subgraph WebObs["5. Backend API, Frontend UI & Observability"]
        REPO["backend/app/repositories/export_repository.py"]
        BE["backend/app/main.py (7 HTTP Endpoints :8000)"]
        FE_API["frontend/src/api/client.ts"]
        FE_APP["frontend/src/App.tsx (:5173)"]
        ORCH["src/monitoring/discord_notifier.py"]
        HLTH["src/monitoring/system_health_check.py"]
    end

    COMPOSE --> DOCK_JUP
    COMPOSE --> HADOOP_ENV
    MAKE --> COMPOSE

    CFG --> BOOT
    SCH --> BOOT
    SPK --> BOOT
    ING --> BOOT
    BOOT --> SLV
    SLV --> GLD
    GLD --> MKT
    GLD --> EXP
    MKT --> EXP

    EXP -->|"Materialize JSON (ADR-001)"| API_JSON
    API_JSON -->|"Local Read-Only (No Spark/HDFS)"| REPO
    REPO --> BE
    BE -->|"REST JSON (< 50ms p95)"| FE_API
    FE_API --> FE_APP

    ORCH -.-> BOOT
    ORCH -.-> SLV
    ORCH -.-> GLD
    BE -.->|"Poll /health 15s"| HLTH

    click COMPOSE "../docker/docker-compose.yml" "Mở cấu hình Docker Compose Profiles"
    click DOCK_JUP "../docker/Dockerfile" "Mở Dockerfile cụm PySpark"
    click HADOOP_ENV "../docker/hadoop.env" "Mở cấu hình Hadoop HDFS"
    click MAKE "../Makefile" "Mở Makefile điều phối 1-click"
    click CI "../.github/workflows/ci.yml" "Mở GitHub Actions CI"
    click SCRIPTS "../scripts/.gitkeep" "Mở thư mục scripts"
    click CFG "../src/core/pipeline_config.py" "Mở cấu hình đường dẫn & HDFS"
    click SCH "../src/core/pipeline_schema.py" "Mở hợp đồng schema Bronze & Silver"
    click SPK "../src/core/spark_runtime.py" "Mở hàm khởi tạo SparkSession"
    click ING "../src/bronze/ingestion.py" "Mở script thu thập dữ liệu vnstock"
    click BOOT "../src/bronze/bootstrap_hdfs.py" "Mở script nạp Bronze lên HDFS"
    click SLV "../src/silver/processing.py" "Mở pipeline làm sạch Silver"
    click GLD "../src/gold/analytics.py" "Mở pipeline phân tích Gold & RowMatrix"
    click MKT "../src/gold/markowitz_optimizer.py" "Mở module tối ưu Markowitz & phân cụm"
    click EXP "../src/serving/export_gold_for_api.py" "Mở exporter JSON tầng Serving"
    click REPO "../backend/app/repositories/export_repository.py" "Mở ExportRepository đọc JSON cục bộ"
    click BE "../backend/app/main.py" "Mở FastAPI entrypoint"
    click FE_API "../frontend/src/api/client.ts" "Mở Frontend API client"
    click FE_APP "../frontend/src/App.tsx" "Mở React Dashboard App"
    click ORCH "../src/monitoring/discord_notifier.py" "Mở Orchestrator kèm Discord alert"
    click HLTH "../src/monitoring/system_health_check.py" "Mở Health Check Daemon 15s"
```

---

## Phần 2: Lộ trình Đọc hiểu Hệ thống trong 15 Phút (15-Minute Onboarding Path)

| Bước | Thời gian | Tệp cần đọc | Câu hỏi kỹ thuật được trả lời sau khi đọc |
| :---: | :---: | :--- | :--- |
| **1** | 2 phút | [AGENTS.md](../AGENTS.md) & [Makefile](../Makefile) | Quy tắc tối cao (`ADR-001`, Red Lines, DQ SLAs, Evidence-First) là gì? Khởi động `web` hoặc `pipeline` bằng 1 lệnh như thế nào? |
| **2** | 2 phút | [docker/docker-compose.yml](../docker/docker-compose.yml) | Hệ thống gồm những container nào, dùng mạng nào (`datalake_net`), và dữ liệu `data/api/` được mount vào Backend ra sao? |
| **3** | 2 phút | [src/core/pipeline_schema.py](../src/core/pipeline_schema.py) & [src/core/pipeline_config.py](../src/core/pipeline_config.py) | Hợp đồng `BRONZE_SCHEMA`, `SILVER_COLUMNS` và các URI HDFS (`/stock-portfolio/{bronze,silver,gold}`) được chuẩn hóa ở đâu? |
| **4** | 2 phút | [src/bronze/ingestion.py](../src/bronze/ingestion.py) & [src/bronze/bootstrap_hdfs.py](../src/bronze/bootstrap_hdfs.py) | 30 mã VN30 được thu thập với rate-limit nào và được nạp lên HDFS Bronze theo định dạng gì? |
| **5** | 2 phút | [src/silver/processing.py](../src/silver/processing.py) | Làm thế nào pipeline khử trùng lặp `(ticker, time)`, mở rộng lưới `1.475` phiên/mã và nội suy *forward-fill* đạt **0% Null**? |
| **6** | 2 phút | [src/gold/analytics.py](../src/gold/analytics.py) & [src/gold/markowitz_optimizer.py](../src/gold/markowitz_optimizer.py) | `daily_return`, ma trận hiệp phương sai `RowMatrix` $30 \times 30$, phân cụm tương quan và bài toán tối ưu Markowitz `SLSQP` được tính như thế nào? |
| **7** | 1.5 phút | [src/serving/export_gold_for_api.py](../src/serving/export_gold_for_api.py) & [backend/app/main.py](../backend/app/main.py) | Vì sao Backend đạt độ trễ `< 50 ms` mà không cần Spark/HDFS? 7 HTTP endpoints hoạt động qua `ExportRepository` ra sao? |
| **8** | 1.5 phút | [frontend/src/App.tsx](../frontend/src/App.tsx) & [frontend/src/pages/PortfolioPage.tsx](../frontend/src/pages/PortfolioPage.tsx) | React Dashboard hiển thị tổng quan thị trường, chi tiết mã và 4 khối trực quan hóa Markowitz như thế nào? |

---

## Phần 3: Cây Tri thức Mở rộng 3 Cấp (Multi-Level Collapsible Knowledge Tree)

<details>
<summary><strong>Tầng 0: Hạ tầng Docker, Điều phối & CI/CD (docker/, scripts/, Makefile, .github/)</strong></summary>

<details>
<summary><code>docker/docker-compose.yml</code> — Hợp nhất 2 Compose Profiles (<code>pipeline</code> &amp; <code>web</code>) — <a href="../docker/docker-compose.yml">Mở tệp</a></summary>

1. **Vai trò & Vị trí trong luồng xử lý:** Điều phối toàn bộ cụm lưu trữ/xử lý phân tán (`namenode`, `datanode`, `jupyter`) và tầng ứng dụng web (`backend`, `frontend`) trên mạng bridge `datalake_net`.
2. **Logic cốt lõi & Cơ chế vận hành:** Tách biệt tài nguyên bằng Compose Profiles (`pipeline` vs `web`); `frontend` chờ `backend` đạt `service_healthy` qua `depends_on`; mount `./data/api` ở chế độ read-only (`:ro`) vào `/app/data/api` của `vn30-backend`.
3. **Hợp đồng Đầu vào / Đầu ra:** Mở các cổng `9870` (NameNode UI), `9000` (HDFS IPC), `8888` (Jupyter Lab), `8000` (FastAPI), `5173` (Vite).
4. **Tham số Cấu hình & Biến Môi trường:** Đọc `./hadoop.env`, `../.env` (`required: false`), `HDFS_BASE_URI=hdfs://namenode:9000`, `HDFS_PROJECT_ROOT=/stock-portfolio`, `SPARK_DRIVER_MEMORY=2g`, `PYTHONPATH=/home/jovyan/work`, `VITE_API_BASE_URL=http://localhost:8000`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Tránh xung đột cổng và tiêu tốn RAM Hadoop khi chỉ cần kiểm tra giao diện web (`make up-web`); volume `../:/home/jovyan/work` đồng bộ trực tiếp dữ liệu export ra host.
6. **Liên kết Chéo:** [docker/Dockerfile](../docker/Dockerfile) | [docker/hadoop.env](../docker/hadoop.env) | [docs/architecture.md](../docs/architecture.md) | [docs/reports/T0105_261201_2030.md](../docs/reports/T0105_261201_2030.md)

</details>

<details>
<summary><code>docker/Dockerfile</code> &amp; <code>docker/hadoop.env</code> — Môi trường PySpark 3.2.1 &amp; Cấu hình HDFS — <a href="../docker/Dockerfile">Dockerfile</a> | <a href="../docker/hadoop.env">hadoop.env</a></summary>

1. **Vai trò & Vị trí:** Cung cấp runtime `jupyter/pyspark-notebook:spark-3.2.1` cho toàn bộ job ETL (`src/`) và thiết lập filesystem mặc định cho cụm Hadoop.
2. **Logic cốt lõi:** Cài đặt `pyspark==3.2.1`, `pandas==1.5.3`, `numpy==1.24.4`, `scipy==1.11.4`, `python-dotenv==1.0.0`, `requests==2.32.5`, `findspark`, `matplotlib`, `seaborn`, `plotly`.
3. **Hợp đồng Đầu vào / Đầu ra:** `WORKDIR /home/jovyan/work`; HDFS giao tiếp qua `hdfs://namenode:9000`.
4. **Tham số Cấu hình:** `CORE_CONF_fs_defaultFS=hdfs://namenode:9000`, `CORE_CONF_hadoop_http_staticuser_user=root`, `HDFS_CONF_dfs_webhdfs_enabled=true`, `HDFS_CONF_dfs_permissions_enabled=false`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Đã loại bỏ `vnstock==3.5.0` khỏi `Dockerfile` do gói này bị gỡ khỏi PyPI, đảm bảo build container thành công 100%; tắt kiểm tra quyền HDFS nội bộ dev để Spark ghi Parquet không bị lỗi permission.
6. **Liên kết Chéo:** [docker/docker-compose.yml](../docker/docker-compose.yml) | [docs/run-pipeline-guide.md](../docs/run-pipeline-guide.md)

</details>

<details>
<summary><code>backend/Dockerfile</code> &amp; <code>frontend/Dockerfile</code> — Container hóa FastAPI &amp; Vite — <a href="../backend/Dockerfile">backend</a> | <a href="../frontend/Dockerfile">frontend</a></summary>

1. **Vai trò & Vị trí:** Đóng gói độc lập FastAPI (`python:3.11-slim`) và React/Vite (`node:20-alpine`) phục vụ cho profile `web`.
2. **Logic cốt lõi:** Backend cài duy nhất `backend/requirements.txt` (không kéo Spark/Hadoop), chạy `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000` kèm `HEALTHCHECK` bằng `urllib.request.urlopen('http://localhost:8000/health')`. Frontend chạy `npm ci` và `npm run dev -- --host 0.0.0.0 --port 5173`.
3. **Hợp đồng Đầu vào / Đầu ra:** Backend đọc `/app/data/api` (`:ro`), phục vụ `:8000`; Frontend phục vụ `:5173`.
4. **Tham số Cấu hình:** `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `VITE_API_BASE_URL`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Giảm kích thước image Backend xuống mức tối thiểu và loại bỏ tình trạng *orphan listener* trên máy host Windows.
6. **Liên kết Chéo:** [backend/.dockerignore](../backend/.dockerignore) | [frontend/.dockerignore](../frontend/.dockerignore) | [docs/reports/T0105_261201_2030.md](../docs/reports/T0105_261201_2030.md)

</details>

<details>
<summary><code>Makefile</code>, <code>scripts/.gitkeep</code> &amp; <code>.github/workflows/ci.yml</code> — Tự động hóa &amp; CI/CD — <a href="../Makefile">Makefile</a> | <a href="../.github/workflows/ci.yml">ci.yml</a></summary>

1. **Vai trò & Vị trí:** Chuẩn hóa lệnh vận hành 1-click (`Makefile`) và kiểm soát chất lượng tự động trước khi merge trên GitHub Actions (`ci.yml`).
2. **Logic cốt lõi:** `Makefile` cung cấp `up-web`, `up-pipeline`, `up-all`, `down`, `logs-web`, `ps`, `test`. `ci.yml` chạy song song 2 job `build-and-test` (`flake8`, `py_compile`, `pytest`) và `frontend-ci` (`npm ci`, `typecheck`, `vitest run`, `vite build`), sau đó `notify-discord` tổng hợp kết quả.
3. **Hợp đồng Đầu vào / Đầu ra:** Exit code `0` cho cả Python và Frontend CI mới gửi thông báo pass lên Discord.
4. **Tham số Cấu hình:** `COMPOSE := docker compose -f docker/docker-compose.yml`, `PYTHONPATH: .`, `secrets.DISCORD_WEBHOOK_URL`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Trong CI không có cụm HDFS nên bước kiểm tra entrypoint dùng `python -m py_compile` thay vì chạy trực tiếp. Thư mục `scripts/` hiện chỉ giữ `.gitkeep`.
6. **Liên kết Chéo:** [docs/observability-and-ci.md](../docs/observability-and-ci.md) | [docs/reports/T0405_261201_2110.md](../docs/reports/T0405_261201_2110.md)

</details>

</details>

<details>
<summary><strong>Tầng 1: Lõi Cấu hình, Runtime &amp; Hợp đồng Dữ liệu (src/core/)</strong></summary>

<details>
<summary><code>src/core/pipeline_config.py</code> — Quản lý Đường dẫn &amp; URI HDFS — <a href="../src/core/pipeline_config.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Nguồn chân lý duy nhất (*Single Source of Truth*) cho mọi đường dẫn lưu trữ local và HDFS xuyên suốt Bronze, Silver, Gold và Serving.
2. **Logic cốt lõi:** `join_storage_path()` phân tách xử lý URI có `://` (qua `urllib.parse`) và `Path` cục bộ; cung cấp `get_default_bronze_hdfs_uri()`, `get_default_silver_hdfs_uri()`, `get_default_gold_root_uri()`, `get_default_gold_outputs()`.
3. **Hợp đồng Đầu vào / Đầu ra:** Local snapshot `data/bronze/vn30_stock_data.csv`, local export `data/api`, HDFS root `hdfs://namenode:9000/stock-portfolio/{bronze,silver,gold}`.
4. **Tham số Cấu hình:** `HDFS_BASE_URI`, `HDFS_PROJECT_ROOT`, `SPARK_MASTER`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Tránh lỗi ghép dấu `/` hoặc `\` giữa Windows host và URI HDFS Linux trong container.
6. **Liên kết Chéo:** [tests/pipeline/test_pipeline_config.py](../tests/pipeline/test_pipeline_config.py) | [docs/data-dictionary.md](../docs/data-dictionary.md)

</details>

<details>
<summary><code>src/core/pipeline_schema.py</code> — Hợp đồng Schema Bronze &amp; Silver — <a href="../src/core/pipeline_schema.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Khóa chặt cấu trúc cột và kiểu dữ liệu chuẩn hóa giữa tầng Bronze và Silver.
2. **Logic cốt lõi:** Định nghĩa `BRONZE_SCHEMA` (`StructType` 7 cột: `time`, `open`, `high`, `low`, `close`, `volume`, `symbol`) và `SILVER_COLUMNS` (`["time", "ticker", "open", "high", "low", "close", "volume"]`).
3. **Hợp đồng Đầu vào / Đầu ra:** Đầu vào CSV 7 cột -> Đầu ra Silver chuẩn hóa tên cột `symbol` thành `ticker`.
4. **Tham số Cấu hình:** Import trực tiếp bởi `bootstrap_hdfs.py` và `processing.py`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Ép schema tường minh khi đọc CSV để tránh lỗi `inferSchema` sai kiểu dữ liệu hoặc tốn thêm 1 pass đọc toàn bộ tệp trên HDFS.
6. **Liên kết Chéo:** [src/bronze/bootstrap_hdfs.py](../src/bronze/bootstrap_hdfs.py) | [src/silver/processing.py](../src/silver/processing.py) | [docs/data-dictionary.md](../docs/data-dictionary.md)

</details>

<details>
<summary><code>src/core/spark_runtime.py</code> — Khởi tạo SparkSession Chuẩn hóa — <a href="../src/core/spark_runtime.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Tạo và cấu hình `SparkSession` dùng chung cho mọi stage PySpark (`bootstrap_hdfs`, `processing`, `analytics`, `export_gold_for_api`).
2. **Logic cốt lõi:** `create_spark_session(app_name, master=None)` thiết lập múi giờ `UTC`, `spark.hadoop.fs.defaultFS` từ `get_hdfs_base_uri()`, bộ nhớ driver và số shuffle partitions.
3. **Hợp đồng Đầu vào / Đầu ra:** Trả về đối tượng `pyspark.sql.SparkSession`.
4. **Tham số Cấu hình:** `SPARK_DRIVER_MEMORY` (`2g`), `SPARK_SQL_SHUFFLE_PARTITIONS` (`8`), `SPARK_MASTER`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Ép `timeZone = UTC` ngăn lệch ngày giao dịch khi chạy giữa Windows host (`+07`) và Docker container.
6. **Liên kết Chéo:** [tests/conftest.py](../tests/conftest.py) | [docs/architecture.md](../docs/architecture.md)

</details>

<details>
<summary><code>src/core/utils.py</code> — Tiện ích Cảnh báo Discord Pipeline — <a href="../src/core/utils.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Gửi thông báo kết quả thực thi pipeline (thành công/lỗi) tới kênh Discord quản trị.
2. **Logic cốt lõi:** `send_discord_report(status, message)` đóng gói Discord Embed (`color: 65280` xanh lá hoặc `16711680` đỏ) và gửi `requests.post(..., timeout=10)`.
3. **Hợp đồng Đầu vào / Đầu ra:** Nhận `status` (`"success"` / `"error"`) và `message` (chuỗi).
4. **Tham số Cấu hình:** `DATA_WEBHOOK_URL` nạp từ `.env` qua `load_dotenv()`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Nếu thiếu `DATA_WEBHOOK_URL` hoặc Discord trả về `HTTPError`/`ConnectionError`/`Timeout`, hàm in log và bỏ qua êm đẹp, không làm sập pipeline dữ liệu chính.
6. **Liên kết Chéo:** [src/monitoring/discord_notifier.py](../src/monitoring/discord_notifier.py) | [docs/observability-and-ci.md](../docs/observability-and-ci.md)

</details>

</details>

<details>
<summary><strong>Tầng 2: Tầng Thu thập &amp; Nạp Thô — Bronze Layer (src/bronze/)</strong></summary>

<details>
<summary><code>src/bronze/ingestion.py</code> — Thu thập Lịch sử OHLCV 30 Mã VN30 — <a href="../src/bronze/ingestion.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Điểm nhập dữ liệu thô từ API chứng khoán `vnstock` (`source="VCI"`) về snapshot cục bộ.
2. **Logic cốt lõi:** `run_ingestion(start_date, end_date)` duyệt tuần tự 30 mã `VN30_TICKERS` bằng `ThreadPoolExecutor(max_workers=1)`, gọi `Quote(symbol=symbol, source="VCI").history(...)`, lọc khoảng ngày và xuất `utf-8-sig` CSV.
3. **Hợp đồng Đầu vào / Đầu ra:** Đầu ra `data/bronze/vn30_stock_data.csv` (43.948 bản ghi, 7 cột khớp `BRONZE_SCHEMA`).
4. **Tham số Cấu hình:** Tham số CLI `--start` (`2020-01-01`), `--end` (`2025-11-30`), delay ngẫu nhiên `random.uniform(3.5, 5.5)` giây.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Cơ chế cache kiểm tra `os.path.exists(output_path)` giúp bỏ qua gọi API nếu đã có snapshot; rate-limit `3.5–5.5s` tránh bị nguồn VCI chặn IP.
6. **Liên kết Chéo:** [docs/data-dictionary.md](../docs/data-dictionary.md) | [docs/run-pipeline-guide.md](../docs/run-pipeline-guide.md)

</details>

<details>
<summary><code>src/bronze/bootstrap_hdfs.py</code> — Nạp Snapshot Bronze lên HDFS — <a href="../src/bronze/bootstrap_hdfs.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Đưa tập dữ liệu thô cục bộ lên hệ thống tệp phân tán HDFS để các job Spark phía sau xử lý (`DQ-BRZ-02`).
2. **Logic cốt lõi:** `bootstrap_to_hdfs(local_input, hdfs_output, spark)` đọc CSV qua `file://` với `BRONZE_SCHEMA`, gộp `coalesce(1)` và ghi đè lên HDFS (`mode("overwrite")`, `header=True`).
3. **Hợp đồng Đầu vào / Đầu ra:** Input `data/bronze/vn30_stock_data.csv` -> Output `hdfs://namenode:9000/stock-portfolio/bronze/vn30_stock_data` (CSV).
4. **Tham số Cấu hình:** CLI `--local-input`, `--hdfs-output` mặc định lấy từ `pipeline_config.py`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Raise `FileNotFoundError` ngay lập tức nếu thiếu tệp snapshot nguồn; giải phóng `SparkSession` trong `finally` nếu tự khởi tạo.
6. **Liên kết Chéo:** [tests/pipeline/test_bootstrap_hdfs.py](../tests/pipeline/test_bootstrap_hdfs.py) | [notebooks/1_walking_skeleton.ipynb](../notebooks/1_walking_skeleton.ipynb)

</details>

</details>

<details>
<summary><strong>Tầng 3: Tầng Làm sạch &amp; Chuẩn hóa — Silver Layer (src/silver/)</strong></summary>

<details>
<summary><code>src/silver/processing.py</code> — Chuẩn hóa, Đồng bộ Lưới 1.475 Phiên &amp; Forward-Fill — <a href="../src/silver/processing.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Biến đổi dữ liệu thô Bronze thành chuỗi thời gian sạch, đồng nhất ngày giao dịch và **0% Null** (`DQ-SLV-01`, `DQ-SLV-02`).
2. **Logic cốt lõi & Thuật toán:**
   - `normalize_columns()` xóa BOM `\ufeff`; `load_bronze_dataframe()` đổi `symbol` $\rightarrow$ `ticker` và kiểm tra đủ 7 cột bắt buộc.
   - `prepare_silver_dataframe()` ép kiểu `DateType`/`DoubleType`/`LongType`, khử trùng lặp `dropDuplicates(["ticker", "time"])`, tạo lưới đầy đủ bằng `all_tickers_df.crossJoin(all_dates_df)` (1.475 phiên/mã).
   - Nội suy *forward-fill* cho `open`, `high`, `low`, `close` qua `Window.partitionBy("ticker").orderBy("time").rowsBetween(unboundedPreceding, 0)` với `F.last(col, ignorenulls=True)` và gán `volume = coalesce(volume, 0)`.
3. **Hợp đồng Đầu vào / Đầu ra:** Input HDFS Bronze CSV -> Output HDFS Silver Parquet (Snappy, `mode("overwrite")`) theo `SILVER_COLUMNS`.
4. **Tham số Cấu hình:** CLI `--input`, `--output` từ `get_default_bronze_hdfs_uri()` và `get_default_silver_hdfs_uri()`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Loại bỏ điểm đầu chuỗi chưa có giá gốc (`dropna(subset=["close"])`) sau *forward-fill*; sử dụng `mode("overwrite")` (full-refresh) đảm bảo tính lũy đẳng (*idempotent*).
6. **Liên kết Chéo:** [tests/pipeline/test_processing.py](../tests/pipeline/test_processing.py) | [notebooks/2_silver_cleansing.ipynb](../notebooks/2_silver_cleansing.ipynb) | [docs/data-dictionary.md](../docs/data-dictionary.md)

</details>

</details>

<details>
<summary><strong>Tầng 4: Tầng Phân tích Định lượng &amp; Markowitz — Gold Layer (src/gold/)</strong></summary>

<details>
<summary><code>src/gold/analytics.py</code> — Tính Tỷ suất Sinh lời, Tổng hợp &amp; Ma trận Hiệp phương sai RowMatrix — <a href="../src/gold/analytics.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Tạo các bảng phân tích định lượng cốt lõi của tầng Gold phục vụ Dashboard và bài toán Markowitz (`DQ-GLD-01`).
2. **Logic cốt lõi & Công thức Toán học:**
   - Lợi suất ngày qua Spark Window `lag("close", 1)`:
     $$r_{i,t} = \text{round}\left(\frac{P_{i,t} - P_{i,t-1}}{P_{i,t-1}}, 4\right)$$
   - Tổng hợp theo `(ticker, year, month)`: `avg_close_price`, `monthly_volatility_range` ($\max(\text{high}) - \min(\text{low})$), `avg_daily_return`, `total_volume`.
   - Tổng hợp thị trường theo `time`: `avg_close_price`, `total_volume`, `avg_daily_return`, `ticker_count`.
   - Ma trận hiệp phương sai phân tán $30 \times 30$: Pivot `time` $\times$ `ticker`, gom vector bằng `VectorAssembler` và tính `RowMatrix.computeCovariance()`.
3. **Hợp đồng Đầu vào / Đầu ra:** Input HDFS Silver Parquet -> Output 4 bảng Gold (`vn30_daily_returns`, `vn30_ticker_monthly_summary`, `vn30_market_daily_summary` dạng Parquet; `vn30_covariance_matrix` dạng CSV `coalesce(1)`).
4. **Tham số Cấu hình:** CLI `--input`, `--gold-root` từ `get_default_gold_outputs()`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Dùng MLlib `RowMatrix` phân tán để tránh tràn RAM Pandas khi mở rộng số mã/phiên; raise `ValueError` nếu thiếu cột ticker khi tính hiệp phương sai.
6. **Liên kết Chéo:** [tests/pipeline/test_analytics.py](../tests/pipeline/test_analytics.py) | [notebooks/3_gold_feature_engineering.ipynb](../notebooks/3_gold_feature_engineering.ipynb) | [notebooks/4_gold_covariance_matrix.ipynb](../notebooks/4_gold_covariance_matrix.ipynb)

</details>

<details>
<summary><code>src/gold/markowitz_optimizer.py</code> — Phân cụm Tương quan &amp; Tối ưu Danh mục Markowitz (BDP26-T0305) — <a href="../src/gold/markowitz_optimizer.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Giải bài toán tối ưu hóa danh mục đầu tư theo Lý thuyết Danh mục Hiện đại (MPT) và phân cụm đa dạng hóa cho 30 mã VN30.
2. **Logic cốt lõi & Công thức Toán học:**
   - **Phân cụm tương quan (`compute_correlation_clusters`):** Quy đổi $\Sigma_{\text{daily}}$ sang tương quan $\rho_{ij} = \frac{\Sigma_{ij}}{\sigma_i \sigma_j}$ và khoảng cách $d_{ij} = \sqrt{2(1 - \rho_{ij})}$, chạy phân cụm phân cấp `linkage(..., method="average")` + `fcluster`.
   - **Tối ưu lồi `SLSQP` (`optimize_markowitz_portfolio`):** Năm hóa $\mu_{\text{annual}} = 252\,\mu_{\text{daily}}$ và $\Sigma_{\text{annual}} = 252\,\Sigma_{\text{daily}}$; giải `max_sharpe` ($\max \frac{w^T \mu - r_f}{\sqrt{w^T \Sigma w}}$), `min_volatility` ($\min \sqrt{w^T \Sigma w}$), `equal_weight` ($w_i = 1/N$) với $\sum w_i = 1$, $0 \le w_i \le w_{\max}$.
   - Sinh **28 điểm đường biên hiệu quả** và chuỗi tăng trưởng tích lũy lịch sử $V_t = 100 \prod_{k \le t}(1 + w^T r_k)$.
3. **Hợp đồng Đầu vào / Đầu ra:** Input `df_returns` &amp; `df_covariance` (hoặc fallback từ `data/api/` qua `build_markowitz_from_local_api`) -> Output JSON `data/api/portfolio/markowitz.json`.
4. **Tham số Cấu hình:** `TRADING_DAYS_PER_YEAR = 252`, `DEFAULT_RISK_FREE_RATE = 0.045`, `DEFAULT_MAX_WEIGHT = 0.25`, `DEFAULT_FRONTIER_POINTS = 28`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Tự động nới trần hiệu dụng `max(max_weight, 1.0 / n_assets)` khi $N$ nhỏ (như trong unit test); cộng ridge $10^{-10} I$ vào $\Sigma_{\text{annual}}$ để ổn định số học; ghi nguyên tử `.tmp` $\rightarrow$ `os.replace()`.
6. **Liên kết Chéo:** [tests/pipeline/test_markowitz_optimizer.py](../tests/pipeline/test_markowitz_optimizer.py) | [backend/app/schemas/portfolio.py](../backend/app/schemas/portfolio.py)

</details>

</details>

<details>
<summary><strong>Tầng 5: Tầng Phục vụ Nguyên tử &amp; FastAPI Backend — Serving Layer (ADR-001)</strong></summary>

<details>
<summary><code>src/serving/export_gold_for_api.py</code> — Kết xuất Nguyên tử Gold sang JSON Serving — <a href="../src/serving/export_gold_for_api.py">Mở tệp</a></summary>

1. **Vai trò & Vị trí:** Cầu nối duy nhất (`ADR-001`) tách biệt hoàn toàn cụm HDFS/Spark khỏi Backend FastAPI (`DQ-SRV-01`).
2. **Logic cốt lõi:** `build_api_payloads()` dựng 5 nhóm payload (`metadata`, `overview`, `ticker_list`/`ticker_details`, `covariance`, `portfolio` qua `optimize_markowitz_portfolio()`); `write_api_payloads()` dọn tệp cũ bằng `_prune_stale_json_files()` và ghi nguyên tử qua `_atomic_write_json()` (`.tmp` $\rightarrow$ `os.replace()`).
3. **Hợp đồng Đầu vào / Đầu ra:** Input 4 bảng HDFS Gold -> Output `data/api/{metadata.json, overview/market_daily_summary.json, tickers/list.json, tickers/<TICKER>.json, covariance/matrix.json, portfolio/markowitz.json}`.
4. **Tham số Cấu hình:** CLI `--gold-root`, `--export-root` mặc định từ `pipeline_config.py`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Ghi nguyên tử ngăn Backend đọc phải JSON dở dang; chuyển đổi các kiểu NumPy/Timestamp sang Python thuần qua `_serialize_value()`.
6. **Liên kết Chéo:** [tests/pipeline/test_export_gold_for_api.py](../tests/pipeline/test_export_gold_for_api.py) | [docs/architecture.md](../docs/architecture.md)

</details>

<details>
<summary><code>backend/app/core/config.py</code> &amp; <code>backend/app/repositories/export_repository.py</code> — Đọc JSON Cục bộ Chỉ-Đọc — <a href="../backend/app/core/config.py">config.py</a> | <a href="../backend/app/repositories/export_repository.py">export_repository.py</a></summary>

1. **Vai trò & Vị trí:** Lớp truy cập dữ liệu chỉ-đọc (`ExportRepository`) phục vụ toàn bộ Services của FastAPI với độ trễ `< 50 ms`.
2. **Logic cốt lõi:** `get_export_root()` trỏ về `<repo_root>/data/api`; `_resolve_export_root()` từ chối mọi đường dẫn chứa `://` (`ValueError`); cung cấp `get_metadata()`, `get_overview()`, `list_tickers()`, `get_ticker_detail(ticker)`, `get_covariance()`, `get_portfolio_markowitz()`.
3. **Hợp đồng Đầu vào / Đầu ra:** Đọc JSON tĩnh từ `data/api/` -> Trả về `dict` / `list[dict]`.
4. **Tham số Cấu hình:** `DATA_API_ROOT = Path("data") / "api"`, `API_V1_PREFIX = "/api/v1"`, `APP_NAME = "VN30 Dashboard API"`, `DEFAULT_CORS_ORIGINS = ["*"]`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Khi thiếu tệp hoặc JSON lỗi cú pháp, ném `ExportDataNotReadyError` (HTTP `503`) hoặc `ExportResourceNotFoundError` (HTTP `404`), đảm bảo không lộ traceback nội bộ.
6. **Liên kết Chéo:** [tests/backend/test_backend_export_repository.py](../tests/backend/test_backend_export_repository.py) | [docs/api-reference.md](../docs/api-reference.md)

</details>

<details>
<summary><code>backend/app/main.py</code>, <code>api/*.py</code>, <code>services/*.py</code> &amp; <code>schemas/*.py</code> — 7 REST API Endpoints — <a href="../backend/app/main.py">main.py</a></summary>

1. **Vai trò & Vị trí:** Cung cấp 7 HTTP GET endpoints chuẩn hóa qua kiến trúc 3 lớp `Router -> Service -> Repository`.
2. **Logic cốt lõi & Endpoints:**
   - [health.py](../backend/app/api/health.py): `GET /health` (`HealthResponse`) &amp; `GET /api/v1/meta` (`MetadataResponse`).
   - [overview.py](../backend/app/api/overview.py): `GET /api/v1/overview` (`OverviewResponse`).
   - [ticker.py](../backend/app/api/ticker.py): `GET /api/v1/tickers` (`list[TickerListItem]`) &amp; `GET /api/v1/tickers/{ticker}` (`TickerDetailResponse`).
   - [covariance.py](../backend/app/api/covariance.py): `GET /api/v1/covariance?tickers=...` (`CovarianceResponse`, trích xuất ma trận con theo thứ tự yêu cầu).
   - [portfolio.py](../backend/app/api/portfolio.py): `GET /api/v1/portfolio/optimize?strategy=...` (`MarkowitzOptimizationResponse`).
3. **Hợp đồng Pydantic (`backend/app/schemas/`):** [common.py](../backend/app/schemas/common.py), [overview.py](../backend/app/schemas/overview.py), [ticker.py](../backend/app/schemas/ticker.py), [covariance.py](../backend/app/schemas/covariance.py), [portfolio.py](../backend/app/schemas/portfolio.py).
4. **Services (`backend/app/services/`):** [metadata_service.py](../backend/app/services/metadata_service.py), [overview_service.py](../backend/app/services/overview_service.py), [ticker_service.py](../backend/app/services/ticker_service.py), [covariance_service.py](../backend/app/services/covariance_service.py), [portfolio_service.py](../backend/app/services/portfolio_service.py).
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Validate chặt dữ liệu trả về bằng `model_validate()`, trả `422` nếu query `strategy` sai enum, `404` nếu ticker không tồn tại, `503` nếu export chưa sẵn sàng.
6. **Liên kết Chéo:** [tests/backend/test_backend_api.py](../tests/backend/test_backend_api.py) | [tests/backend/test_backend_portfolio_api.py](../tests/backend/test_backend_portfolio_api.py) | [docs/api-reference.md](../docs/api-reference.md)

</details>

</details>

<details>
<summary><strong>Tầng 6: Giao diện Trực quan &amp; Giám sát Vận hành (frontend/src/, src/monitoring/)</strong></summary>

<details>
<summary><code>frontend/src/App.tsx</code>, <code>api/client.ts</code>, <code>types/api.ts</code> &amp; <code>formatters.ts</code> — Điều hướng, Client &amp; Định dạng — <a href="../frontend/src/App.tsx">App.tsx</a> | <a href="../frontend/src/api/client.ts">client.ts</a></summary>

1. **Vai trò & Vị trí:** Quản lý trạng thái tải dữ liệu bất đồng bộ, điều hướng 2 tab (`Tổng quan Thị trường & Chi tiết Mã` vs `Tối ưu Danh mục Markowitz`) và chuẩn hóa hiển thị số/ngày tiếng Việt.
2. **Logic cốt lõi:** `client.ts` dùng `fetch` gọi `API_BASE_URL`, chuẩn hóa lỗi FastAPI thành `ApiRequestError(status, statusText, detail)`. `formatters.ts` dùng `Intl.NumberFormat("vi-VN")` và `Intl.DateTimeFormat("vi-VN")`.
3. **Hợp đồng Đầu vào / Đầu ra:** Khớp 1-1 với Pydantic schemas qua [frontend/src/types/api.ts](../frontend/src/types/api.ts).
4. **Tham số Cấu hình:** `VITE_API_BASE_URL` (mặc định `http://localhost:8000`).
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Dùng `requestRef` trong `App.tsx` chống race condition khi đổi mã nhanh; các hàm `format*` kiểm tra `Number.isFinite` và trả fallback `"Chưa có"`.
6. **Liên kết Chéo:** [frontend/src/formatters.ts](../frontend/src/formatters.ts) | [frontend/src/formatters.test.ts](../frontend/src/formatters.test.ts) | [frontend/src/api/client.test.ts](../frontend/src/api/client.test.ts)

</details>

<details>
<summary><code>frontend/src/pages/DashboardPage.tsx</code>, <code>TickerPage.tsx</code> &amp; <code>PortfolioPage.tsx</code> — 3 Trang Trực quan hóa — <a href="../frontend/src/pages/DashboardPage.tsx">DashboardPage</a> | <a href="../frontend/src/pages/TickerPage.tsx">TickerPage</a> | <a href="../frontend/src/pages/PortfolioPage.tsx">PortfolioPage</a></summary>

1. **Vai trò & Vị trí:** Hiển thị toàn bộ chỉ số thị trường VN30, phân tích từng mã cổ phiếu và tối ưu hóa danh mục Markowitz bằng SVG thuần + CSS.
2. **Logic cốt lõi:**
   - `DashboardPage.tsx`: Metric Cards, Insight Cards (biến động 7 phiên, khối lượng/lợi suất bình quân), chuỗi phiên gần đây và thông tin Provenance.
   - `TickerPage.tsx`: Biểu đồ/bảng `monthly_summary`, `daily_returns`, và cặp tương quan `covariance` mạnh/yếu nhất.
   - `PortfolioPage.tsx`: 4 khối Markowitz (Bộ chọn 3 chiến lược + KPI, Đường biên hiệu quả SVG kèm 30 mã theo màu cụm, Bảng phân bổ tỷ trọng + huy hiệu cụm, Biểu đồ tăng trưởng tích lũy Backtest SVG).
3. **Hợp đồng Đầu vào / Đầu ra:** Nhận props đã typed từ `App.tsx`.
4. **Tham số Cấu hình:** Giao diện định kiểu tập trung tại [frontend/src/styles.css](../frontend/src/styles.css).
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Không phụ thuộc thư viện chart nặng bên ngoài giúp bundle Vite gọn nhẹ (`~183 kB` JS); có Skeleton loading và nút `Thử lại` khi lỗi `503`/mạng.
6. **Liên kết Chéo:** [frontend/package.json](../frontend/package.json) | [frontend/vitest.config.ts](../frontend/vitest.config.ts)

</details>

<details>
<summary><code>src/monitoring/discord_notifier.py</code> &amp; <code>src/monitoring/system_health_check.py</code> — Điều phối &amp; Giám sát — <a href="../src/monitoring/discord_notifier.py">discord_notifier</a> | <a href="../src/monitoring/system_health_check.py">system_health_check</a></summary>

1. **Vai trò & Vị trí:** Điều phối chạy pipeline 3 bước (`Bronze -> Silver -> Gold`) và daemon giám sát liên tục Backend API.
2. **Logic cốt lõi:** `start_pipeline()` chạy tuần tự `bootstrap_to_hdfs` $\rightarrow$ `run_processing` $\rightarrow$ `run_analytics` và kiểm tra `looks_like_hdfs_error()`. `monitor_system()` poll `GET http://localhost:8000/health` mỗi `15s` (`CHECK_INTERVAL = 15`), dùng máy trạng thái (`START`, `OK`, `404_ERROR`, `DOWN`) để chỉ báo Discord khi đổi trạng thái.
3. **Hợp đồng Đầu vào / Đầu ra:** Trả về dict đường dẫn `{bronze, silver, returns, ...}` hoặc gửi Discord Embed.
4. **Tham số Cấu hình:** `DATA_WEBHOOK_URL`, `HEALTH_WEBHOOK_URL` từ `.env`.
5. **Lý do Thiết kế & Xử lý Ngoại lệ:** Phát hiện lỗi kết nối `namenode` để gợi ý chạy từ container `jupyter`; chống spam webhook bằng kiểm tra chuyển đổi trạng thái.
6. **Liên kết Chéo:** [src/core/utils.py](../src/core/utils.py) | [docs/observability-and-ci.md](../docs/observability-and-ci.md)

</details>

</details>

---

## Phần 4: Ma trận Thống kê Hiện trạng & Độ phủ Kiểm thử (Inventory & Coverage Matrix)

| Phân hệ / Tầng | Tệp mã nguồn chính | Cổng Chất lượng / Ràng buộc (`DQ SLAs`) | Tệp Kiểm thử Tương ứng | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **Core Config & Schema** | [pipeline_config.py](../src/core/pipeline_config.py), [pipeline_schema.py](../src/core/pipeline_schema.py), [spark_runtime.py](../src/core/spark_runtime.py) | Không hardcode URI; ép `BRONZE_SCHEMA` &amp; `SILVER_COLUMNS` | [test_pipeline_config.py](../tests/pipeline/test_pipeline_config.py) | Ready |
| **Bronze Ingestion &amp; HDFS** | [ingestion.py](../src/bronze/ingestion.py), [bootstrap_hdfs.py](../src/bronze/bootstrap_hdfs.py) | `DQ-BRZ-01`, `DQ-BRZ-02` (đủ 7 cột, file tồn tại, rate-limit `3.5–5.5s`) | [test_bootstrap_hdfs.py](../tests/pipeline/test_bootstrap_hdfs.py) | Ready |
| **Silver Cleansing** | [processing.py](../src/silver/processing.py) | `DQ-SLV-01`, `DQ-SLV-02` (dedup `(ticker, time)`, lưới 1.475 phiên, 0% Null) | [test_processing.py](../tests/pipeline/test_processing.py) | Ready |
| **Gold &amp; Markowitz Quant** | [analytics.py](../src/gold/analytics.py), [markowitz_optimizer.py](../src/gold/markowitz_optimizer.py) | `DQ-GLD-01` (không `NaN`/`Inf`, $\sum w_i = 1$, $0 \le w_i \le 0.25$) | [test_analytics.py](../tests/pipeline/test_analytics.py), [test_markowitz_optimizer.py](../tests/pipeline/test_markowitz_optimizer.py) | Ready |
| **Serving Exporter (`ADR-001`)** | [export_gold_for_api.py](../src/serving/export_gold_for_api.py) | `DQ-SRV-01` (đủ nhóm JSON, dọn file cũ, ghi nguyên tử `.tmp` $\rightarrow$ `os.replace`) | [test_export_gold_for_api.py](../tests/pipeline/test_export_gold_for_api.py) | Ready |
| **FastAPI Backend** | [main.py](../backend/app/main.py), [export_repository.py](../backend/app/repositories/export_repository.py), `api/*.py`, `services/*.py` | `ADR-001` (chỉ đọc local `data/api/`, từ chối `://`, HTTP `503`/`404`) | [test_backend_export_repository.py](../tests/backend/test_backend_export_repository.py), [test_backend_api.py](../tests/backend/test_backend_api.py), [test_backend_portfolio_api.py](../tests/backend/test_backend_portfolio_api.py) | Ready |
| **React/TypeScript Frontend** | [App.tsx](../frontend/src/App.tsx), [client.ts](../frontend/src/api/client.ts), [formatters.ts](../frontend/src/formatters.ts), `pages/*.tsx` | `tsc --noEmit` + `tsc -b && vite build` + Vitest | [formatters.test.ts](../frontend/src/formatters.test.ts), [client.test.ts](../frontend/src/api/client.test.ts) | Ready |
| **Observability &amp; CI/CD** | [discord_notifier.py](../src/monitoring/discord_notifier.py), [system_health_check.py](../src/monitoring/system_health_check.py), [ci.yml](../.github/workflows/ci.yml) | `flake8`, `py_compile`, `pytest`, `frontend-ci`, poll `/health` 15s | Xác minh qua GitHub Actions CI &amp; Docker E2E | Ready |

### Liên kết Nhanh Hệ thống Quản trị &amp; Bằng chứng (`BDP26`)
| Tài liệu / Thư mục | Vai trò | Đường dẫn |
| :--- | :--- | :--- |
| **Hiến pháp Dự án** | Quy chuẩn tối cao, Red Lines, Data Contracts &amp; DQ SLAs | [AGENTS.md](../AGENTS.md) |
| **Nhật ký Phiên làm việc** | Lưu vết công việc &amp; bằng chứng chạy lệnh theo phiên | [docs/daily-logs/](../docs/daily-logs/) |
| **Biên bản Sửa lỗi** | Ghi nhận RCA &amp; Code Diff khi khắc phục sự cố | [docs/bug-fixes/](../docs/bug-fixes/) |
| **Biên bản Nghiệm thu Task** | Đối chiếu DoD &amp; log kiểm thử theo từng Task ID | [docs/reports/](../docs/reports/) |
| **Tài liệu Đặc tả Kỹ thuật** | Kiến trúc, Từ điển dữ liệu, API Reference, CI/CD &amp; Hướng dẫn chạy | [architecture.md](architecture.md) · [data-dictionary.md](data-dictionary.md) · [api-reference.md](api-reference.md) · [observability-and-ci.md](observability-and-ci.md) · [run-pipeline-guide.md](run-pipeline-guide.md) |

