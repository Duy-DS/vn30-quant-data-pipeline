from pyspark.sql.functions import col, mean, when, isnan, count, lag
from pyspark.sql.window import Window
from pyspark.sql.types import DoubleType, StringType, TimestampType
from pyspark.sql import functions as F

def clean_data(df):
    """
    Cleaning & Validation Pipeline:
    - Impute missing values (forward fill cho price)
    - Remove giá trị âm
    - Detect & xử lý outliers (IQR)
    - Validate ticker thuộc VN30
    - Enforce schema consistency
    """

    print("   [Cleaning] Đang xử lý dữ liệu thô...")

    # =========================
    # 1. Schema Enforcement
    # =========================
    df = (
        df.withColumn("date", col("date").cast(TimestampType()))
          .withColumn("ticker", col("ticker").cast(StringType()))
          .withColumn("price", col("price").cast(DoubleType()))
          .withColumn("volume", col("volume").cast(DoubleType()))
    )

    # =========================
    # 2. Remove giá trị âm
    # =========================
    df = df.filter((col("price") >= 0) & (col("volume") >= 0))

    # =========================
    # 3. Impute Missing Values
    # =========================
    # Forward fill price theo từng ticker
    window_spec = Window.partitionBy("ticker").orderBy("date")

    df = df.withColumn(
        "price",
        F.last("price", ignorenulls=True).over(window_spec)
    )

    # Mean-fill cho volume nếu còn null
    mean_volume = df.select(mean("volume")).collect()[0][0]
    df = df.fillna({"volume": mean_volume})

    # =========================
    # 4. Outlier Detection (IQR)
    # =========================
    quantiles = df.approxQuantile("price", [0.25, 0.75], 0.01)
    Q1, Q3 = quantiles
    IQR = Q3 - Q1

    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR

    # Winsorize (cap) thay vì drop
    df = df.withColumn(
        "price",
        when(col("price") < lower_bound, lower_bound)
        .when(col("price") > upper_bound, upper_bound)
        .otherwise(col("price"))
    )

    # =========================
    # 5. Ticker Validation (VN30)
    # =========================
    vn30_list = [
        "ACB","BCM","BID","BVH","CTG","FPT","GAS","GVR","HDB","HPG",
        "MBB","MSN","MWG","NVL","PDR","PLX","POW","SAB","SSI","STB",
        "TCB","TPB","VCB","VHM","VIB","VIC","VJC","VNM","VPB","VRE"
    ]

    df = df.filter(col("ticker").isin(vn30_list))

    print("   [Cleaning] Hoàn tất xử lý dữ liệu.")

    return df