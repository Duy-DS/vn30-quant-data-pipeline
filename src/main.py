# src/main.py
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
import time
import sys
import os
import pandas as pd

from utils import send_discord_alert
import config
import cleaning
import aggregation
import ingestion 
import optimization

def main():
    start_time = time.time()
    send_discord_alert("[INFO] START: Pipeline is starting data processing... (System Architect Mode)", "info")

    try:
        # 1. Khởi tạo Spark
        spark = SparkSession.builder \
            .appName("Group4_BigData_Architect") \
            .master("local[*]") \
            .config("spark.sql.execution.arrow.pyspark.enabled", "true") \
            .getOrCreate()
        
        spark.sparkContext.setLogLevel("ERROR")

        # 2. Tự động kiểm tra và tải dữ liệu nếu thư mục data trống
        data_dir = os.path.join(os.getcwd(), 'data')
        if not os.path.exists(data_dir) or len([f for f in os.listdir(data_dir) if f.endswith(".csv")]) < 30:
            print("-> Data directory empty or missing files. Downloading VN30 data...")
            ingestion.download_data()

        # 3. Đọc dữ liệu thật từ các file CSV đã tải
        # Spark sẽ đọc song song tất cả các file .csv trong folder data
        # Define schema explicitly or ensure header is read correctly
        df_raw = spark.read.csv(f"{data_dir}/*.csv", header=True, inferSchema=True)
        
        df_raw = df_raw.withColumn(
            "ticker",
            F.regexp_extract(F.input_file_name(), r"([^\\/]+)\.csv$", 1)
        ).filter(F.col("ticker") != "")

        print("-> Sample tickers from filename extraction:")
        df_raw.select("ticker").distinct().show(50, truncate=False)

        ticker_count = df_raw.select("ticker").distinct().count()
        print(f"-> Distinct tickers detected: {ticker_count}")
        
        row_count = df_raw.count()
        print(f"-> Loaded {row_count} rows from VN30 data.")

        # 4. Xử lý qua module của thành viên (Cleaning - Member 2)
        # Note: clean_data needs to return a DataFrame compatible with aggregation
        df_clean = cleaning.clean_data(df_raw)
        
        # 5. Data Aggregation & Transformation (Member 3 Placeholder)
        # Convert Spark DataFrame to customized Pandas DataFrame for Optimization
        df_wide = aggregation.aggregate_data(df_clean)
        
        # 6. Core Logic: Markowitz Portfolio Optimization (System Architect)
        print("-> Running Markowitz Optimization...")
        opt_results = optimization.calculate_optimal_portfolio(df_wide)
        
        # Output Results
        print("\n" + "="*40)
        print("   OPTIMAL PORTFOLIO ALLOCATION")
        print("="*40)
        print(f"   Expected Annual Return: {opt_results['expected_annual_return'] * 100:.2f}%")
        print(f"   Annual Volatility:      {opt_results['annual_volatility'] * 100:.2f}%")
        print(f"   Sharpe Ratio:           {opt_results['sharpe_ratio']:.4f}")
        print("-" * 40)
        print("   Weights:")
        for ticker, weight in opt_results['optimal_weights'].items():
            if weight > 0.01: # Show only significant weights
                print(f"   - {ticker}: {weight * 100:.2f}%")
        print("="*40 + "\n")

        # 7. Tính toán Metrics vận hành
        duration = round(time.time() - start_time, 2)
        
        stats = {
            "Total Records": f"{row_count:,} rows",
            "Execution Time": f"{duration}s",
            "Sharpe Ratio": f"{opt_results['sharpe_ratio']:.2f}",
            "Top Stock": max(opt_results['optimal_weights'], key=opt_results['optimal_weights'].get)
        }

        send_discord_alert("[SUCCESS] Pipeline completed Markowitz optimization!", "success", metrics=stats)
        
        spark.stop()

    except Exception as e:
        error_msg = f"[CRITICAL ERROR] {str(e)}"
        print(error_msg)
        send_discord_alert(error_msg, "error")
        sys.exit(1)

if __name__ == "__main__":
    main()