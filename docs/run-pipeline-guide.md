# Hướng dẫn Triển khai & Vận hành End-to-End

Tài liệu này hướng dẫn cài đặt môi trường, cấu hình biến môi trường, chạy toàn bộ pipeline Medallion trên Docker HDFS/Spark, xuất dữ liệu Serving JSON sang `data/api/`, khởi chạy Backend FastAPI + Frontend React/Vite và chạy bộ kiểm thử `pytest`.

---

## 1. Yêu cầu Môi trường

- **Docker Desktop** (hoặc Docker Engine + Docker Compose v2) đang hoạt động.
- **Python 3.10+** (cho Backend API, bộ test `pytest` và script giám sát trên máy host).
- **Node.js & npm** (cho Frontend React + Vite).
- **Cổng mạng cần trống trên máy host:**
  - `9870`: Hadoop NameNode Web UI
  - `9000`: Hadoop HDFS IPC
  - `8888`: Jupyter Lab (`jupyter-workspace`)
  - `8000`: FastAPI Backend (`uvicorn`)
  - `5173`: Vite Frontend Dev Server
- **Dữ liệu đầu vào mặc định:** Tệp snapshot [data/bronze/vn30_stock_data.csv](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/data/bronze/vn30_stock_data.csv) đã có sẵn trong repository.

---

## 2. Cấu hình Biến Môi trường

### 2.1. Tệp `.env` tại thư mục gốc repository
Tạo tệp `.env` ở thư mục gốc của repo (tệp này được mount/nạp tự động vào container `jupyter-workspace` qua `env_file: ../.env` trong [docker/docker-compose.yml](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/docker-compose.yml) và được đọc bởi `python-dotenv` trong `src/core/utils.py`, `src/monitoring/system_health_check.py`):

```env
DATA_WEBHOOK_URL=https://discord.com/api/webhooks/...
HEALTH_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

> Nếu chưa cấu hình các webhook này, pipeline và monitor vẫn chạy bình thường nhưng sẽ bỏ qua bước gửi thông báo lên Discord.

### 2.2. Biến môi trường HDFS & Spark
- Cấu hình Hadoop cụm được đặt cố định trong [docker/hadoop.env](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docker/hadoop.env) (`CORE_CONF_fs_defaultFS=hdfs://namenode:9000`, `HDFS_CONF_dfs_webhdfs_enabled=true`, `HDFS_CONF_dfs_permissions_enabled=false`).
- Các biến mặc định cho PySpark trong [src/core/pipeline_config.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/pipeline_config.py) và [src/core/spark_runtime.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/spark_runtime.py):
  - `HDFS_BASE_URI` (mặc định: `hdfs://namenode:9000`)
  - `HDFS_PROJECT_ROOT` (mặc định: `/stock-portfolio`)
  - `SPARK_DRIVER_MEMORY` (mặc định: `2g`)
  - `SPARK_SQL_SHUFFLE_PARTITIONS` (mặc định: `8`)
  - `SPARK_MASTER` (tùy chọn, để trống nếu dùng mặc định của container)

---

## 3. Vận hành Pipeline Big Data (Docker)

Chạy toàn bộ các lệnh dưới đây từ **thư mục gốc của repository**.

### Bước 1: Khởi động cụm Docker HDFS & PySpark (hoặc toàn bộ Stack qua Compose Profiles)
Sử dụng tệp `docker/docker-compose.yml` (hỗ trợ `Makefile` 1-click):
```powershell
# Khởi động cụm Pipeline (namenode, datanode, jupyter-workspace)
make up-pipeline
# Hoặc: docker compose -f docker/docker-compose.yml --profile pipeline up -d --build

# Khởi động chỉ tầng Web (backend :8000 + frontend :5173)
make up-web
# Hoặc: docker compose -f docker/docker-compose.yml --profile web up -d --build

# Khởi động toàn bộ cả Pipeline + Web
make up-all

# Dừng và dọn sạch container/network/orphan listeners
make down
docker compose -f docker/docker-compose.yml --profile "*" ps
```
Kiểm tra 3 container `namenode`, `datanode`, `jupyter-workspace` đều ở trạng thái `Up`:
- NameNode Web UI: `http://localhost:9870`
- Jupyter Lab: `http://localhost:8888`

### Bước 2: (Tùy chọn) Thu thập lại dữ liệu Bronze từ `vnstock`
Nếu cần tải mới dữ liệu thô từ nguồn VCI (yêu cầu kết nối Internet và xóa/đổi tên tệp `data/bronze/vn30_stock_data.csv` cũ trước đó, vì `src/bronze/ingestion.py` sẽ bỏ qua nếu tệp đã tồn tại):
```powershell
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/bronze/ingestion.py --start 2020-01-01 --end 2025-11-30
```

### Bước 3: Chạy Pipeline Bronze → Silver → Gold
**Cách 1 (Khuyến nghị — dùng Orchestrator kèm cảnh báo Discord):**
```powershell
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/monitoring/discord_notifier.py
```

**Cách 2 (Chạy thủ công từng giai đoạn):**
```powershell
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/bronze/bootstrap_hdfs.py
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/silver/processing.py
docker compose -f docker/docker-compose.yml exec jupyter python /home/jovyan/work/src/gold/analytics.py
```

### Bước 4: Xác nhận kết quả trên HDFS Gold
```powershell
docker compose -f docker/docker-compose.yml exec namenode hdfs dfs -ls /stock-portfolio/gold
```
Đảm bảo có đủ 4 thư mục đầu ra:
- `/stock-portfolio/gold/vn30_daily_returns`
- `/stock-portfolio/gold/vn30_ticker_monthly_summary`
- `/stock-portfolio/gold/vn30_market_daily_summary`
- `/stock-portfolio/gold/vn30_covariance_matrix`

### Bước 5: Export dữ liệu Gold sang Serving JSON (`data/api/`)
```powershell
docker compose -f docker/docker-compose.yml exec jupyter bash -lc "export PYTHONPATH=/home/jovyan/work && python /home/jovyan/work/src/serving/export_gold_for_api.py"
```
> **Lưu ý quan trọng:** Phải thiết lập `PYTHONPATH=/home/jovyan/work` để script tìm được các module `pipeline_config` và `spark_runtime`.

Kiểm tra nhanh trên PowerShell tại máy host:
```powershell
Get-ChildItem -Recurse -File data\api | Select-Object FullName
python -c "import json, pathlib; meta=json.loads(pathlib.Path('data/api/metadata.json').read_text(encoding='utf-8')); print(meta['source_gold_root'], meta['latest_data_date'], len(meta['available_tickers']))"
```

---

## 4. Khởi chạy Backend, Frontend & Health Monitor (Local Host)

### Bước 1: Chạy Backend FastAPI (Terminal 1)
```powershell
python -m pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --host localhost --port 8000 --reload
```
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### Bước 2: Chạy Frontend React + Vite (Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```
- Dashboard URL: `http://localhost:5173` (mặc định gọi API tại `http://localhost:8000`, có thể ghi đè bằng biến `VITE_API_BASE_URL`).

### Bước 3: (Tùy chọn) Chạy Bot giám sát sức khỏe API (Terminal 3)
```powershell
python src\system_health_check.py
```
Bot sẽ gửi thông báo khởi động lên Discord (`HEALTH_WEBHOOK_URL`) và kiểm tra `http://localhost:8000/health` mỗi 15 giây.

---

## 5. Chạy Bộ Kiểm thử (`pytest`)

Từ thư mục gốc repository (khuyến nghị chạy các bài test không phụ thuộc HDFS trực tiếp):

```powershell
# Chạy kiểm thử Exporter, Repository và FastAPI Backend
pytest -q tests/pipeline/test_export_gold_for_api.py tests/backend/test_backend_export_repository.py tests/backend/test_backend_api.py

# Chạy toàn bộ bộ test (bao gồm PySpark Silver/Gold local[1])
pytest -q
```

---

## 6. Xử lý Lỗi Vận hành Thường gặp

| Triệu chứng / Lỗi | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'pipeline_config'` khi chạy exporter | Quên thiết lập `PYTHONPATH` trong container `jupyter`. | Chạy qua `bash -lc "export PYTHONPATH=/home/jovyan/work && python /home/jovyan/work/src/serving/export_gold_for_api.py"`. |
| Lỗi `namenode` / `UnknownHostException` / `Connection refused` | Chạy `src/silver/processing.py` hoặc `src/monitoring/discord_notifier.py` trực tiếp trên Windows host thay vì trong container Docker. | Khởi động Docker stack và thực thi lệnh qua `docker compose -f docker/docker-compose.yml exec jupyter ...`. |
| `src/bronze/ingestion.py` không gọi API `vnstock` | Tệp `data/bronze/vn30_stock_data.csv` đã tồn tại sẵn nên cơ chế cache bỏ qua bước tải. | Xóa hoặc đổi tên tệp `data/bronze/vn30_stock_data.csv` trước khi chạy lại `src/bronze/ingestion.py`. |
| Backend API trả về HTTP `503 Service Unavailable` | Chưa có dữ liệu trong `data/api/` hoặc chưa chạy `export_gold_for_api.py` sau khi xử lý Gold. | Chạy lại bước Export Gold sang `data/api/` (Mục 3, Bước 5). |
| Frontend không hiển thị dữ liệu / lỗi Network | Backend chưa chạy ở cổng `8000` hoặc `CORS`/URL cấu hình sai. | Đảm bảo `uvicorn` đang chạy tại `http://localhost:8000` và kiểm tra `http://localhost:8000/health`. |

---

## Tài liệu liên quan
- [Đặc tả Kiến trúc Hệ thống](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/architecture.md)
- [Từ điển Dữ liệu & Đặc tả Luồng ETL Medallion](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/data-dictionary.md)
- [Đặc tả Giao tiếp Backend API (FastAPI Reference)](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/api-reference.md)
- [Đặc tả Giám sát Vận hành, Kiểm thử & CI/CD](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/observability-and-ci.md)
