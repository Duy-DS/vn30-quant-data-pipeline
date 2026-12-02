from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

BRONZE_SCHEMA = StructType(
    [
        StructField("time", StringType(), True),
        StructField("open", DoubleType(), True),
        StructField("high", DoubleType(), True),
        StructField("low", DoubleType(), True),
        StructField("close", DoubleType(), True),
        StructField("volume", LongType(), True),
        StructField("symbol", StringType(), True),
    ]
)

SILVER_COLUMNS = ["time", "ticker", "open", "high", "low", "close", "volume"]
