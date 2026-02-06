from pyspark.sql import SparkSession
import time
import sys
import os

# Import modules
from utils import send_discord_alert
import config
# Import module của thành viên
import cleaning
import aggregation

def main():
    start_time = time.time()
    # Thông báo bắt đầu nhẹ nhàng
    send_discord_alert("🔄 **START:** Pipeline đang khởi động dữ liệu...", "info")

    try:
        # 1. Khởi tạo Spark
        spark = SparkSession.builder.appName("Group4_BigData").master("local[*]").getOrCreate()

        # 2. Giả lập dữ liệu (Thực tế là df = spark.read...)
        data = [("User1", "2023-01-01", 100), ("User2", "2023-01-01", None), ("User1", "2023-01-02", 200)]
        df_raw = spark.createDataFrame(data, ["user_id", "date", "amount"])
        
        # 3. Xử lý
        df_clean = cleaning.clean_data(df_raw)
        df_final = aggregation.aggregate_data(df_clean)

        # 4. Tính toán Metrics (Đây là điểm khác biệt với GitHub)
        duration = round(time.time() - start_time, 2)
        row_count = df_final.count()
        
        # Chuẩn bị bảng thông số
        stats = {
            "Rows Processed": f"{row_count} records",
            "Execution Time": f"{duration}s",
            "Spark Version": spark.version,
            "Environment": "Local-Dev"
        }

        # Gửi báo cáo thành công với các cột thông số
        send_discord_alert("✅ **SUCCESS:** Dữ liệu đã được tổng hợp thành công!", "success", metrics=stats)
        
        spark.stop()

    except Exception as e:
        error_msg = f"🚨 **CRITICAL ERROR:** {str(e)}"
        send_discord_alert(error_msg, "error")
        sys.exit(1)

if __name__ == "__main__":
    main()