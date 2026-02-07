# Big Data Project: Vietnam Stock Market Data Processing with Apache Spark

> **Đề tài:** Xử lý dữ liệu chứng khoán Việt Nam quy mô lớn bằng Apache Spark để phục vụ tối ưu danh mục đầu tư.  
> **Giai đoạn:** Bước 4 - Xử lý dữ liệu trong Big Data Pipeline.

---

## 1. Giới thiệu
Dự án này là một phần của đồ án học phần **Dữ liệu lớn (Big Data)**. Mục tiêu chính là xây dựng một quy trình xử lý dữ liệu lớn từ thu thập đến phân tích, cụ thể là pipeline xử lý dữ liệu phân tán sử dụng **Apache Spark** để làm sạch, biến đổi và tổng hợp dữ liệu giao dịch chứng khoán.

Kết quả đầu ra của dự án là bộ dữ liệu sạch, đã được tính toán các chỉ số tài chính (Lợi suất, Độ lệch chuẩn), được lưu trữ lại trên HDFS  để sẵn sàng phục vụ cho bài toán **Tối ưu hóa danh mục đầu tư theo mô hình Markowitz** – mở rộng từ các nghiên cứu trước đây về VN30 giai đoạn 2020-2025.

---

## 2. Thông tin đồ án

* **Môn học:** Dữ liệu lớn.
* **Hình thức:** Đồ án theo nhóm (4 thành viên).
* **Phạm vi thực hiện:** Nhóm lựa chọn và thực hiện **01 công đoạn** trong Big Data Pipeline.
* **Công đoạn đã chọn:** **Bước 4 - Xử lý dữ liệu **.
* **Công cụ chính:** Apache Spark & HDFS.

> **Lưu ý về Dữ liệu:**  
> Vì lý do bảo mật và dung lượng, các file dữ liệu thô (`data/*.csv`) không được đưa lên Git.  
> Chỉ file `.gitkeep` được giữ lại để duy trì cấu trúc thư mục.  
> Khi clone repo về, vui lòng chạy `python src/ingestion.py` để tự động tải lại bộ dữ liệu mới nhất.

---

## 3. Câu hỏi nghiên cứu

Để đảm bảo tính học thuật và thực tiễn, dự án tập trung giải quyết 3 vấn đề chính:

1.  **Scalability (Khả năng mở rộng):** Làm thế nào để xử lý hiệu quả hàng triệu bản ghi giao dịch (Tick data/Order matching) của toàn bộ thị trường chứng khoán Việt Nam trong 10 năm mà không gặp lỗi tràn bộ nhớ (OOM)?
2.  **Data Quality (Chất lượng dữ liệu):** Làm thế nào để phát hiện và loại bỏ các giao dịch nhiễu (outliers), lỗi dữ liệu sàn (data spikes) trong môi trường phân tán để không làm sai lệch kết quả tối ưu hóa Markowitz?
3.  **Optimization Readiness (Tính sẵn sàng):** Làm thế nào để chuyển đổi dữ liệu từ dạng nhật ký giao dịch (Transactional/Long format) sang dạng ma trận hiệp phương sai (Covariance Matrix/Wide format) quy mô lớn?

---

## 4. Kiến trúc hệ thống

Dựa trên yêu cầu của Bước 4 trong tài liệu đồ án, luồng xử lý dữ liệu được thiết kế như sau:

```mermaid
graph LR
    A[HDFS: Raw Data] -->|Input| B(Apache Spark)
    B --> C{Data Processing}
    C -->|Cleaning| D[Filter & Clean Data]
    C -->|Transformation| E[Calculate Returns & Volatility]
    C -->|Aggregation| F[Resample Time Series]
    F -->|Output| G[HDFS: Processed Parquet]
```

Chi tiết các bước xử lý:

- Bước 1: Nhận dữ liệu
  - Đọc dữ liệu thô từ hệ thống lưu trữ phân tán HDFS.
  - Định dạng đầu vào: CSV hoặc JSON (giả lập kết quả từ Nhóm Thu thập dữ liệu/Nhóm 1 & 2).

- Bước 2: Làm sạch dữ liệu
  - Schema Validation: Kiểm tra và ép kiểu dữ liệu (Timestamp, Double, String).
  - Null Handling: Loại bỏ các bản ghi thiếu thông tin giá hoặc khối lượng.
  - Outlier Detection: Loại bỏ các mức giá bất thường (biến động quá trần/sàn trong tích tắc) bằng phương pháp thống kê.

- Bước 3: Biến đổi & Tổng hợp
  - Resampling: Tổng hợp dữ liệu từ cấp độ Tick/Phút $\rightarrow$ Ngày/Tuần.
  - Feature Engineering:
    - Tính toán Log Returns (Lợi suất logarit) cho từng mã cổ phiếu.
    - Tính toán Moving Average, StdDev (Độ lệch chuẩn) để đo lường rủi ro.
  - Pivot: Chuyển đổi dữ liệu để tạo bảng các vector lợi suất (phục vụ tính ma trận tương quan).

- Bước 4: Lưu trữ

  - Ghi dữ liệu đã xử lý ngược lại xuống HDFS.

  - Định dạng lưu trữ: Parquet (để tối ưu hóa dung lượng và tốc độ truy vấn cho nhóm Phân tích sau này).
 
---

## 5. Phân công công việc

| Thành viên | Vai trò (Role) | Nhiệm vụ chính (Main Tasks) | Đầu ra (Deliverables) |
| :--- | :--- | :--- | :--- |
| **Thành viên 1 (Leader)** | **System Architect** | - Thiết lập môi trường Hadoop & Spark Cluster.<br>- Xây dựng kiến trúc Pipeline xử lý chính.<br>- Viết code logic tài chính cốt lõi (tính toán Markowitz params). | - Source code khung (Skeleton).<br>- Script tính toán logic tài chính. |
| **Thành viên 2** | **Data Engineer 1** | - Chuyên trách module **Cleaning**.<br>- Xử lý dữ liệu nhiễu, null, outlier.<br>- Viết UDF (User Defined Function) để validate mã chứng khoán. | - Module `cleaning.py`.<br>- Báo cáo chất lượng dữ liệu. |
| **Thành viên 3** | **Data Engineer 2** | - Chuyên trách module **Aggregation**.<br>- Thực hiện các phép biến đổi GroupBy, Window Functions.<br>- Pivot dữ liệu sang dạng ma trận (Wide format). | - Module `aggregation.py`.<br>- Bảng dữ liệu dạng Ma trận hiệp phương sai. |
| **Thành viên 4** | **DevOps & QA** | - Quản lý I/O với HDFS (Input/Output).<br>- Viết Unit Test kiểm tra tính đúng đắn của dữ liệu.<br>- Benchmark hiệu năng hệ thống (đo thời gian xử lý). | - Cấu trúc thư mục HDFS.<br>- Báo cáo hiệu năng & Test cases. |

---

## 6. Yêu cầu cài đặt & Chạy

### Prerequisites
- Java 8+
- Hadoop HDFS (Docker hoặc Cluster thực tế)
- Apache Spark 3.x
- Python 3.10+ (PySpark)

### 📘 Hướng dẫn chi tiết cho thành viên nhóm
Vui lòng đọc file **[TEAM_GUIDE.md](TEAM_GUIDE.md)** để biết cách cài đặt môi trường, chạy pipeline và nhận nhiệm vụ chi tiết.

```bash
# Quick Start
pip install -r requirements.txt
python src/main.py
```

---

## 7. Roadmap phát triển

---

## 8. Tài liệu tham khảo
