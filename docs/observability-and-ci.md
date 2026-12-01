# Đặc tả Giám sát Vận hành, Kiểm thử & CI/CD

Tài liệu này mô tả cơ chế giám sát sức khỏe hệ thống, cảnh báo qua Discord Webhook, ma trận kiểm thử tự động (`pytest`) và quy trình CI/CD trên GitHub Actions, trích xuất từ [src/monitoring/discord_notifier.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/monitoring/discord_notifier.py), [src/core/utils.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/utils.py), [src/monitoring/system_health_check.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/monitoring/system_health_check.py), thư mục `tests/` và [.github/workflows/ci.yml](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/.github/workflows/ci.yml).

---

## 1. Observability & Alerting (Giám sát & Cảnh báo Discord)

```mermaid
flowchart LR
    subgraph PipelineAlert["Luồng Cảnh báo Pipeline"]
        ORCH["src/monitoring/discord_notifier.py\n(start_pipeline)"]
        UTILS["src/core/utils.py\n(send_discord_report)"]
        ENV1[".env: DATA_WEBHOOK_URL"]
        ORCH -->|success / error| UTILS
        ENV1 -.-> UTILS
    end

    subgraph HealthMonitor["Luồng Giám sát Backend API"]
        MON["src/monitoring/system_health_check.py\n(monitor_system, mỗi 15s)"]
        API["GET http://localhost:8000/health\n(timeout=5s)"]
        ENV2[".env: HEALTH_WEBHOOK_URL"]
        MON --> API
        ENV2 -.-> MON
    end

    DISCORD["Discord Channels\n(Embeds POST, timeout=10s)"]
    UTILS --> DISCORD
    MON --> DISCORD
```

### 1.1. Orchestrator & Thông báo Pipeline (`src/monitoring/discord_notifier.py` & `src/core/utils.py`)
- **Chức năng:** Hàm `start_pipeline()` trong [src/monitoring/discord_notifier.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/monitoring/discord_notifier.py) điều phối tuần tự 3 bước:
  1. `bootstrap_to_hdfs()` (từ `src/bronze/bootstrap_hdfs.py`)
  2. `run_processing()` (từ `src/silver/processing.py`)
  3. `run_analytics()` (từ `src/gold/analytics.py`)
- **Xử lý lỗi HDFS:** Hàm `looks_like_hdfs_error(error)` kiểm tra các chuỗi lỗi đặc trưng (`"namenode"`, `"connection refused"`, `"unknownhostexception"`, `"standbyexception"`, `"filesystem closed"`, `"failed on local exception"`). Nếu khớp, thông báo lỗi sẽ đính kèm hướng dẫn khởi động Docker stack và chạy từ container `jupyter`.
- **Cơ chế gửi Discord (`src/core/utils.py`):**
  - Nạp biến `DATA_WEBHOOK_URL` từ `.env` qua `load_dotenv()`. Nếu thiếu biến này, hàm `send_discord_report(status, message)` in thông báo lỗi ra stdout và bỏ qua việc gửi.
  - Gửi HTTP `POST` với `timeout=10` giây và kiểm tra `response.raise_for_status()` (bắt riêng `HTTPError`, `ConnectionError`, `Timeout`).
  - **Payload Embed:**
    ```json
    {
      "embeds": [
        {
          "title": "✅ Data Pipeline Report",
          "description": "Pipeline completed successfully.\n- Bronze: ...\n- Silver: ...\n- Gold root: ...",
          "color": 65280
        }
      ]
    }
    ```
    (Trạng thái `success`: title `"✅ Data Pipeline Report"`, `color: 65280`; trạng thái `error`: title `"❌ Data Pipeline Report"`, `color: 16711680`).

### 1.2. Giám sát Sức khỏe API (`src/monitoring/system_health_check.py`)
- **Cấu hình mặc định:**
  - `API_URL = "http://localhost:8000/health"`
  - `CHECK_INTERVAL = 15` (giây)
  - Nạp `HEALTH_WEBHOOK_URL` từ tệp `.env` ở thư mục gốc repository (`_root_dir/.env`).
- **Máy trạng thái & Các mốc sự kiện kích hoạt (`monitor_system`):**
  Script duy trì biến `current_status` (khởi tạo `"START"`) để chỉ gửi cảnh báo khi có sự chuyển đổi trạng thái, tránh spam webhook:

| Trạng thái / Sự kiện | Điều kiện kích hoạt | Title Embed | Color Code |
| :--- | :--- | :--- | :--- |
| Khởi động | Ngay khi gọi `monitor_system()` | `🚀 Health Monitor Started` | `3447003` (Xanh dương) |
| Phục hồi / Hoạt động | `GET /health` trả về `200` và `current_status != "OK"` | `✅ API Recovered` | `65280` (Xanh lá) |
| Thiếu Endpoint | `GET /health` trả về `404` và `current_status != "404_ERROR"` | `⚠️ API 404 Not Found` | `16776960` (Vàng) |
| Lỗi HTTP khác | Mã HTTP khác `200`/`404` và `current_status != "DOWN"` | `❌ API Error` | `16711680` (Đỏ) |
| Mất kết nối | `requests.exceptions.ConnectionError` và `current_status != "DOWN"` | `🔴 API Unreachable` | `16711680` (Đỏ) |

---

## 2. Chiến lược Kiểm thử (Testing Matrix)

Toàn bộ kiểm thử tự động nằm trong thư mục `tests/` và sử dụng `pytest` cùng fixture `spark` (`local[1]`, `spark.ui.enabled=false`, `spark.sql.shuffle.partitions=1`) trong [tests/conftest.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/conftest.py).

| Tệp kiểm thử | Phạm vi / Module đích | Các Test Case & Hành vi được kiểm chứng |
| :--- | :--- | :--- |
| [test_pipeline_config.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/pipeline/test_pipeline_config.py) | `src/core/pipeline_config.py` | - `test_join_storage_path_supports_local_paths`: ghép đường dẫn local.<br>- `test_join_storage_path_supports_hdfs_uris`: ghép URI `hdfs://namenode:9000/...`.<br>- `test_default_hdfs_paths_share_same_namespace`: đồng nhất namespace `/stock-portfolio/` cho Bronze, Silver, Gold. |
| [test_bootstrap_hdfs.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/pipeline/test_bootstrap_hdfs.py) | `src/bronze/bootstrap_hdfs.py` | - `test_bootstrap_to_hdfs_writes_csv_directory`: đọc CSV theo `BRONZE_SCHEMA` và ghi thư mục CSV đầu ra với đủ 7 cột. |
| [test_processing.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/pipeline/test_processing.py) | `src/silver/processing.py` | - `test_prepare_silver_dataframe_deduplicates_and_forward_fills`: khử trùng lặp `(ticker, time)`, mở rộng lưới ngày, nội suy *forward-fill* cho `close`, gán `volume=0` cho ngày khuyết.<br>- `test_run_processing_is_idempotent_for_same_snapshot`: chạy 2 lần cùng snapshot cho kết quả đếm dòng giống nhau (`6`). |
| [test_analytics.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/pipeline/test_analytics.py) | `src/gold/analytics.py` | - `test_calculate_features_builds_ticker_and_market_summaries`: kiểm chứng tính `daily_return`, `avg_close_price`, `monthly_volatility_range`, `total_volume`, `avg_daily_return`, `ticker_count`. |
| [test_export_gold_for_api.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/pipeline/test_export_gold_for_api.py) | `src/serving/export_gold_for_api.py` | - `test_build_api_payloads_creates_backend_serving_contract`: dựng payload `metadata`, `overview`, `ticker_list`, `ticker_details`, `covariance`.<br>- `test_export_gold_for_api_writes_expected_json_files`: ghi đủ bộ tệp JSON bằng `_FakeSpark`.<br>- `test_export_gold_for_api_prunes_stale_ticker_json_files_on_rerun`: xóa tệp `<TICKER>.json` cũ (`BBB.json`) khi mã không còn trong dữ liệu mới. |
| [test_backend_export_repository.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/backend/test_backend_export_repository.py) | `backend/app/repositories/` & `backend/app/services/` | - `test_export_repository_reads_fixture_files`: đọc fixture JSON, chuẩn hóa ticker chữ thường (`"aaa"` → `"AAA"`).<br>- `test_services_return_expected_shapes_and_filters`: kiểm tra `MetadataService`, `OverviewService`, `TickerService`, `CovarianceService`.<br>- `test_repository_raises_for_unknown_ticker`: ném `ExportResourceNotFoundError` cho mã `"ZZZ"`. |
| [test_backend_api.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/tests/backend/test_backend_api.py) | `backend/app/main.py` & `backend/app/api/*` | - `test_backend_api_serves_mvp_routes`: dùng `TestClient` kiểm tra HTTP `200` và payload JSON của cả 6 route (`/health`, `/api/v1/meta`, `/api/v1/overview`, `/api/v1/tickers`, `/api/v1/tickers/AAA`, `/api/v1/covariance?tickers=BBB`). |

---

## 3. CI/CD Pipeline (GitHub Actions)

Quy trình CI được định nghĩa tại [.github/workflows/ci.yml](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/.github/workflows/ci.yml) với tên workflow **`Data Pipeline CI`**:

- **Trigger:** Tự động kích hoạt khi `push` hoặc `pull_request` trên tất cả các nhánh (`branches: [ "**" ]`).
- **Môi trường chạy (`build-and-test`):** `ubuntu-latest`, thiết lập `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: 'true'`.
- **Các bước thực thi tuần tự:**
  1. **Checkout repository:** `actions/checkout@v4`.
  2. **Set up Java 11:** `actions/setup-java@v4` (`java-version: '11'`, `distribution: 'temurin'`).
  3. **Set up Python 3.10:** `actions/setup-python@v5` (`python-version: "3.10"`).
  4. **Cache pip dependencies:** `actions/cache@v4` theo hash của `**/requirements.txt`.
  5. **Install dependencies:** Cài đặt `requirements.txt`, cùng `flake8` và `pytest`.
  6. **Lint with flake8:**
     - Dừng build ngay nếu có lỗi cú pháp hoặc biến chưa định nghĩa: `flake8 src/ --count --select=E9,F63,F7,F82 --show-source --statistics`.
     - Quét cảnh báo style với `--exit-zero --max-complexity=10 --max-line-length=127`.
  7. **Syntax Check:** Chạy `python -m py_compile src/monitoring/discord_notifier.py src/monitoring/system_health_check.py src/serving/export_gold_for_api.py` để kiểm tra cú pháp mà không cần kết nối cụm HDFS trong môi trường CI.
  8. **Run tests with pytest:** Thiết lập `PYTHONPATH: .` và chạy `pytest -v --tb=short`.
  9. **Notify Discord on Success / Failure:** Sử dụng `curl` gửi JSON payload tới `${{ secrets.DISCORD_WEBHOOK_URL }}` tương ứng với điều kiện `if: success()` hoặc `if: failure()`.

---

## Tài liệu liên quan
- [Đặc tả Kiến trúc Hệ thống](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/architecture.md)
- [Hướng dẫn Triển khai & Vận hành End-to-End](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/run-pipeline-guide.md)

