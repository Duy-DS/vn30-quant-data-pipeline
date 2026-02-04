from pyspark.sql import SparkSession
import time
import sys
import os

# Import modules
from src.utils import send_discord_alert
from src import config
# Import module của thành viên (sẽ code sau)
from src import cleaning, aggregation

def main():
    start_time = time.time()
    send_discord_alert("🔄 **START:** Pipeline đang khởi động...", "info")

    try:
        # 1. Khởi tạo Spark
        spark = SparkSession.builder \
            .appName("Group4_BigData_Pipeline") \
            .master("local[*]") \
            .getOrCreate()
        
        print("-> Đã khởi tạo Spark Session.")

        # 2. Đọc dữ liệu (Giả lập)
        # Trong thực tế: df = spark.read.csv(config.INPUT_PATH)
        data = [("User1", "2023-01-01", 100), ("User2", "2023-01-01", None), ("User1", "2023-01-02", 200)]
        df_raw = spark.createDataFrame(data, ["user_id", "date", "amount"])
        
        # 3. Gọi Module Cleaning (Thành viên 2)
        print("-> Đang gọi module Cleaning...")
        df_clean = cleaning.clean_data(df_raw)
        
        # 4. Gọi Module Aggregation (Thành viên 3)
        print("-> Đang gọi module Aggregation...")
        df_final = aggregation.aggregate_data(df_clean)

        # 5. Show kết quả test
        df_final.show()
        
        # 6. Báo cáo thành công
        duration = round(time.time() - start_time, 2)
        msg = f"✅ **SUCCESS:** Pipeline chạy xong trong {duration}s.\n- Rows output: {df_final.count()}"
        send_discord_alert(msg, "success")
        
        spark.stop()

    except Exception as e:
        # Báo lỗi khẩn cấp
        error_msg = f"🚨 **CRITICAL ERROR:** {str(e)}"
        send_discord_alert(error_msg, "error")
        sys.exit(1)

if __name__ == "__main__":
    main()