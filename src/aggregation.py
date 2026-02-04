from pyspark.sql.functions import sum, count

def aggregate_data(df):
    """
    TODO: Thành viên 3 viết code tổng hợp dữ liệu ở đây.
    Yêu cầu: Group by User và tính tổng tiền.
    """
    print("   [Aggregation] Đang tổng hợp dữ liệu...")
    
    # Code mẫu tạm thời
    df_agg = df.groupBy("user_id").agg(sum("amount").alias("total_spent"))
    
    return df_agg