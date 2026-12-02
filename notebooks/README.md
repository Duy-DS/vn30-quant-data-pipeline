# Experimental Notebooks (`notebooks/`)

Thư mục này chứa 4 Jupyter Notebook thử nghiệm ban đầu để kiểm chứng kết nối cụm Spark/HDFS và các công thức biến đổi dữ liệu trước khi đóng gói thành pipeline Python chuẩn hóa trong `src/`:

1. **`1_walking_skeleton.ipynb`**: Khởi tạo khung kết nối Spark (`findspark`) và kiểm tra luồng đọc/ghi cơ bản với HDFS.
2. **`2_silver_cleansing.ipynb`**: Thử nghiệm chuẩn hóa kiểu dữ liệu ngày tháng (`to_date(col("time"), "yyyy-MM-dd")`) và làm sạch dữ liệu tầng Silver.
3. **`3_gold_feature_engineering.ipynb`**: Thử nghiệm công thức tính tỷ suất sinh lời hàng ngày ($R_t = \frac{P_t - P_{t-1}}{P_{t-1}}$) và các bảng tổng hợp tầng Gold.
4. **`4_gold_covariance_matrix.ipynb`**: Thử nghiệm tính độ lệch chuẩn ($\sigma$) và ma trận hiệp phương sai ($\text{Cov}(X, Y)$) phục vụ bài toán tối ưu hóa danh mục đầu tư.

