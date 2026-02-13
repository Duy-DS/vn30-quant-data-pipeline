from pyspark.sql.functions import col

def clean_data(df):
    """
    TODO: Thành viên 2 viết code xử lý dữ liệu bẩn ở đây.
    Yêu cầu: Xử lý null, lọc giá trị âm.
    """
    print("   [Cleaning] Đang xử lý dữ liệu thô...")
    
    # Code mẫu tạm thời (xóa dòng null)
    # Thành viên 2 sẽ sửa lại đoạn này sau
    df_cleaned = df.dropna()
    
    return df_cleaned