# Từ điển Dữ liệu & Đặc tả Luồng ETL Medallion

Tài liệu này mô tả chi tiết cấu trúc dữ liệu (schema), quy tắc biến đổi và công thức tính toán tại từng tầng trong kiến trúc Medallion của dự án, được trích xuất trực tiếp từ [src/core/pipeline_schema.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/pipeline_schema.py), [src/core/pipeline_config.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/pipeline_config.py), [src/bronze/bootstrap_hdfs.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/bronze/bootstrap_hdfs.py), [src/silver/processing.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/silver/processing.py), [src/gold/analytics.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/gold/analytics.py) và [src/serving/export_gold_for_api.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/serving/export_gold_for_api.py).

---

## 1. Tổng quan Luồng Dữ liệu (Data Lineage)

```mermaid
flowchart TD
    B_LOCAL["data/bronze/vn30_stock_data.csv\n(CSV, 43,948 rows, 30 mã VN30)"]
    B_HDFS["HDFS Bronze: /stock-portfolio/bronze/vn30_stock_data\n(CSV, coalesce(1), header=True)"]
    S_HDFS["HDFS Silver: /stock-portfolio/silver/vn30_silver_data\n(Parquet, full-refresh)"]

    G_RET["HDFS Gold: vn30_daily_returns (Parquet)"]
    G_MON["HDFS Gold: vn30_ticker_monthly_summary (Parquet)"]
    G_MKT["HDFS Gold: vn30_market_daily_summary (Parquet)"]
    G_COV["HDFS Gold: vn30_covariance_matrix (CSV, coalesce(1))"]

    API_META["data/api/metadata.json"]
    API_OV["data/api/overview/market_daily_summary.json"]
    API_TL["data/api/tickers/list.json"]
    API_TD["data/api/tickers/<TICKER>.json"]
    API_COV["data/api/covariance/matrix.json"]

    B_LOCAL -->|bootstrap_to_hdfs| B_HDFS
    B_HDFS -->|prepare_silver_dataframe| S_HDFS
    S_HDFS -->|calculate_features| G_RET
    G_RET -->|groupBy ticker, year, month| G_MON
    G_RET -->|groupBy time| G_MKT
    G_RET -->|calculate_covariance_matrix / RowMatrix| G_COV

    G_RET -->|export_gold_for_api| API_META
    G_RET --> API_TL
    G_RET --> API_TD
    G_MON --> API_TL
    G_MON --> API_TD
    G_MKT --> API_OV
    G_COV --> API_COV
```

---

## 2. Bronze Layer (Dữ liệu Thô)

### 2.1. Thu thập dữ liệu (`src/bronze/ingestion.py`)
- Hàm `run_ingestion(start_date, end_date)` sử dụng thư viện `vnstock` (`Quote(symbol=symbol, source="VCI")`) để tải dữ liệu lịch sử cho 30 mã cổ phiếu trong `VN30_TICKERS` (mặc định `--start 2020-01-01`, `--end 2025-11-30`).
- Cơ chế giới hạn tốc độ: chạy tuần tự với `ThreadPoolExecutor(max_workers=1)` và `random.uniform(3.5, 5.5)` giây giữa các lần gọi để tránh vượt ngưỡng rate-limit của nguồn API.
- Cơ chế cache cục bộ: nếu tệp `data/bronze/vn30_stock_data.csv` đã tồn tại, bước gọi API được bỏ qua và trả về ngay tên tệp hiện có.

### 2.2. Bootstrap lên HDFS (`src/bronze/bootstrap_hdfs.py`)
- Hàm `bootstrap_to_hdfs()` đọc tệp CSV cục bộ bằng `BRONZE_SCHEMA` và ghi đè lên HDFS tại `hdfs://namenode:9000/stock-portfolio/bronze/vn30_stock_data` dưới dạng thư mục CSV (`coalesce(1).write.mode("overwrite").option("header", True).csv(...)`).

### 2.3. Schema tầng Bronze (`BRONZE_SCHEMA`)
Trích xuất từ [src/core/pipeline_schema.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/core/pipeline_schema.py):

| Tên cột | Kiểu PySpark | Nullable | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `time` | `StringType()` | `True` | Ngày giao dịch dạng chuỗi (ví dụ `"2020-01-02"`). |
| `open` | `DoubleType()` | `True` | Giá mở cửa trong phiên. |
| `high` | `DoubleType()` | `True` | Giá cao nhất trong phiên. |
| `low` | `DoubleType()` | `True` | Giá thấp nhất trong phiên. |
| `close` | `DoubleType()` | `True` | Giá đóng cửa trong phiên. |
| `volume` | `LongType()` | `True` | Khối lượng khớp lệnh trong phiên. |
| `symbol` | `StringType()` | `True` | Mã cổ phiếu (30 mã rổ VN30). |

---

## 3. Silver Layer (Dữ liệu Đã Làm Sạch)

- **Đường dẫn HDFS mặc định:** `hdfs://namenode:9000/stock-portfolio/silver/vn30_silver_data`
- **Định dạng lưu trữ:** Parquet (`mode("overwrite")` — full-refresh).
- **Module xử lý:** [src/silver/processing.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/silver/processing.py).

### 3.1. Quy tắc biến đổi & Làm sạch
1. **Chuẩn hóa tên cột (`normalize_columns`):** Loại bỏ ký tự BOM (`\ufeff`) và khoảng trắng thừa (`strip()`) ở tên tất cả các cột.
2. **Chuẩn hóa định danh mã cổ phiếu:** Nếu tồn tại cột `symbol` và chưa có cột `ticker`, đổi tên `symbol` → `ticker`. Kiểm tra sự tồn tại của 7 cột bắt buộc (`time`, `ticker`, `open`, `high`, `low`, `close`, `volume`).
3. **Ép kiểu dữ liệu (`prepare_silver_dataframe`):**
   - `time` → `DateType` bằng `F.to_date("time")`.
   - `open`, `high`, `low`, `close` → `DoubleType` (`cast("double")`).
   - `volume` → `LongType` (`cast("long")`).
4. **Khử trùng lặp:** Loại bỏ bản ghi thiếu `ticker` hoặc `time` (`dropna(subset=["ticker", "time"])`), sau đó khử trùng lặp theo cặp khóa `(ticker, time)` bằng `dropDuplicates(["ticker", "time"])`.
5. **Mở rộng lưới ngày giao dịch (Trading Date Grid):** Tạo tích Đề-các (`crossJoin`) giữa tập `ticker` duy nhất và tập `time` duy nhất trên toàn thị trường, sau đó `left` join với dữ liệu đã khử trùng lặp.
6. **Nội suy Forward-Fill & Xử lý khuyết thiếu:**
   - Sử dụng `Window.partitionBy("ticker").orderBy("time").rowsBetween(Window.unboundedPreceding, 0)`.
   - Với các cột giá (`open`, `high`, `low`, `close`): điền giá trị hợp lệ gần nhất trước đó bằng `F.last(F.col(column), ignorenulls=True).over(window_spec)`.
   - Với cột `volume`: gán `0` cho các ngày không có giao dịch/khuyết thiếu bằng `F.coalesce(F.col("volume"), F.lit(0).cast("long"))`.
   - Loại bỏ các dòng đầu chuỗi trước ngày niêm yết đầu tiên của mã (nơi `close` vẫn là `null` sau forward-fill) bằng `.dropna(subset=["close"])`.
7. **Sắp xếp & Chọn cột chuẩn:** Chọn đúng thứ tự `SILVER_COLUMNS = ["time", "ticker", "open", "high", "low", "close", "volume"]` và sắp xếp theo `("ticker", "time")`.

### 3.2. Schema tầng Silver (`SILVER_COLUMNS`)

| Tên cột | Kiểu PySpark / Parquet | Nullable | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `time` | `DateType` | `False` (sau `dropna`) | Ngày giao dịch chuẩn hóa kiểu ngày. |
| `ticker` | `StringType` | `False` (sau `dropna`) | Mã cổ phiếu VN30 (đổi tên từ `symbol`). |
| `open` | `DoubleType` | `True` (đã forward-fill) | Giá mở cửa sau nội suy. |
| `high` | `DoubleType` | `True` (đã forward-fill) | Giá cao nhất sau nội suy. |
| `low` | `DoubleType` | `True` (đã forward-fill) | Giá thấp nhất sau nội suy. |
| `close` | `DoubleType` | `False` (sau `dropna`) | Giá đóng cửa sau nội suy. |
| `volume` | `LongType` | `False` | Khối lượng giao dịch (`0` nếu ngày nghỉ/khuyết). |

---

## 4. Gold Layer (Dữ liệu Phân tích Định lượng)

- **Thư mục gốc HDFS mặc định:** `hdfs://namenode:9000/stock-portfolio/gold`
- **Module xử lý:** [src/gold/analytics.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/gold/analytics.py).

### 4.1. Tỷ suất sinh lời hàng ngày (`vn30_daily_returns`)
- **Đường dẫn:** `hdfs://namenode:9000/stock-portfolio/gold/vn30_daily_returns` (Parquet).
- **Thuật toán & Công thức:** Dùng `Window.partitionBy("ticker").orderBy("time")` lấy giá đóng cửa phiên liền trước $P_{t-1}$ (`F.lag("close", 1)`). Tính tỷ suất sinh lời đơn giản và làm tròn 4 chữ số thập phân:
  $$R_t = \text{round}\left(\frac{\text{close}_t - \text{close}_{t-1}}{\text{close}_{t-1}}, 4\right)$$
  Các bản ghi đầu tiên của mỗi mã có `daily_return` là `null` được loại bỏ bằng `.dropna(subset=["daily_return"])`.
- **Schema:** Gồm toàn bộ 7 cột của Silver (`time`, `ticker`, `open`, `high`, `low`, `close`, `volume`) cộng thêm:

| Tên cột | Kiểu PySpark | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- |
| `daily_return` | `DoubleType` | Tỷ suất sinh lời theo ngày, làm tròn 4 chữ số thập phân. |

### 4.2. Tổng hợp theo tháng cho từng mã (`vn30_ticker_monthly_summary`)
- **Đường dẫn:** `hdfs://namenode:9000/stock-portfolio/gold/vn30_ticker_monthly_summary` (Parquet).
- **Thuật toán:** Trích xuất `year = F.year("time")`, `month = F.month("time")`, nhóm theo `("ticker", "year", "month")` và sắp xếp theo `("ticker", "year", "month")`.

| Tên cột | Kiểu PySpark | Công thức / Nguồn |
| :--- | :--- | :--- |
| `ticker` | `StringType` | Mã cổ phiếu. |
| `year` | `IntegerType` | Năm dương lịch (`F.year("time")`). |
| `month` | `IntegerType` | Tháng trong năm (`1`–`12`, `F.month("time")`). |
| `avg_close_price` | `DoubleType` | `F.round(F.avg("close"), 2)` — Giá đóng cửa trung bình tháng. |
| `monthly_volatility_range` | `DoubleType` | `F.round(F.max("high") - F.min("low"), 2)` — Biên độ dao động giá trong tháng. |
| `avg_daily_return` | `DoubleType` | `F.round(F.avg("daily_return"), 4)` — Lợi suất ngày trung bình trong tháng. |
| `total_volume` | `LongType` | `F.sum("volume").cast("long")` — Tổng khối lượng giao dịch trong tháng. |

### 4.3. Tổng hợp thị trường theo ngày (`vn30_market_daily_summary`)
- **Đường dẫn:** `hdfs://namenode:9000/stock-portfolio/gold/vn30_market_daily_summary` (Parquet).
- **Thuật toán:** Nhóm `df_returns` theo `time` và sắp xếp tăng dần theo `time`.

| Tên cột | Kiểu PySpark | Công thức / Nguồn |
| :--- | :--- | :--- |
| `time` | `DateType` | Ngày giao dịch. |
| `avg_close_price` | `DoubleType` | `F.round(F.avg("close"), 2)` — Giá đóng cửa bình quân toàn rổ. |
| `total_volume` | `LongType` | `F.sum("volume").cast("long")` — Tổng khối lượng toàn rổ trong ngày. |
| `avg_daily_return` | `DoubleType` | `F.round(F.avg("daily_return"), 4)` — Lợi suất bình quân toàn rổ trong ngày. |
| `ticker_count` | `LongType` | `F.countDistinct("ticker")` — Số lượng mã có dữ liệu trong phiên. |

### 4.4. Ma trận Hiệp phương sai (`vn30_covariance_matrix`)
- **Đường dẫn:** `hdfs://namenode:9000/stock-portfolio/gold/vn30_covariance_matrix` (CSV, `coalesce(1)`, `header=True`).
- **Thuật toán phân tán (`calculate_covariance_matrix`):**
  1. Pivot `df_returns` theo `time` (hàng) và `ticker` (cột) lấy giá trị `F.first("daily_return")`, điền `0` cho ô thiếu (`.na.fill(0)`).
  2. Gom toàn bộ cột mã cổ phiếu thành vector đặc trưng `"features"` bằng `pyspark.ml.feature.VectorAssembler`.
  3. Chuyển cột `"features"` thành RDD các mảng dense vector và khởi tạo `pyspark.mllib.linalg.distributed.RowMatrix`.
  4. Gọi `matrix.computeCovariance().toArray()` để tính ma trận hiệp phương sai mẫu phân tán phục vụ bài toán tối ưu hóa danh mục Markowitz.
  5. Chuyển đổi thành Spark DataFrame với cột đầu tiên `ticker` và 30 cột tương ứng 30 mã VN30, ghi ra CSV.

---

## 5. Serving Layer (`data/api/*.json`)

Script [src/serving/export_gold_for_api.py](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/src/serving/export_gold_for_api.py) đọc 4 tập dữ liệu Gold từ HDFS, chuyển hóa qua `build_api_payloads()` và ghi ra hệ thống tệp JSON cục bộ tại `data/api/` (đồng thời dọn dẹp các tệp JSON cũ dư thừa bằng `_prune_stale_json_files()`):

| Bảng Gold đầu vào | Tệp JSON đầu ra trong `data/api/` | Nội dung chính |
| :--- | :--- | :--- |
| `vn30_daily_returns`, `vn30_ticker_monthly_summary`, `vn30_market_daily_summary` | `metadata.json` | Thời gian export (`generated_at`), `source_gold_root`, `latest_data_date`, `date_range`, `available_tickers`, đường dẫn tương đối `datasets`, và bộ đếm `totals`. |
| `vn30_market_daily_summary` | `overview/market_daily_summary.json` | Bản ghi mới nhất (`latest_snapshot`) và toàn bộ chuỗi thời gian thị trường (`series`). |
| `vn30_daily_returns`, `vn30_ticker_monthly_summary` | `tickers/list.json` | Danh sách 30 mã kèm `latest_month`, `date_range` và số điểm dữ liệu `points`. |
| `vn30_daily_returns`, `vn30_ticker_monthly_summary` | `tickers/<TICKER>.json` (30 tệp) | Chi tiết chuỗi `monthly_summary` và `daily_returns` của từng mã. |
| `vn30_covariance_matrix` | `covariance/matrix.json` | Danh sách `tickers` theo thứ tự cột và ma trận 2 chiều `matrix` ($30 \times 30$). |

---

## Tài liệu liên quan
- [Đặc tả Kiến trúc Hệ thống](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/architecture.md)
- [Đặc tả Giao tiếp Backend API (FastAPI Reference)](file:///f:/Study%20Materials/specialized_subject/Big%20Data/BigData_PJ_v2/docs/api-reference.md)

