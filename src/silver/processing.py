import argparse
import logging
from typing import Optional

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from src.core.pipeline_config import get_default_bronze_hdfs_uri, get_default_silver_hdfs_uri
from src.core.pipeline_schema import BRONZE_SCHEMA, SILVER_COLUMNS
from src.core.spark_runtime import create_spark_session

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)


def normalize_columns(df: DataFrame) -> DataFrame:
    normalized = [column.replace("\ufeff", "").strip() for column in df.columns]
    return df.toDF(*normalized)


def load_bronze_dataframe(spark, bronze_uri: str) -> DataFrame:
    df = spark.read.option("header", True).schema(BRONZE_SCHEMA).csv(bronze_uri)
    df = normalize_columns(df)

    if "symbol" in df.columns and "ticker" not in df.columns:
        df = df.withColumnRenamed("symbol", "ticker")

    required_columns = {"time", "ticker", "open", "high", "low", "close", "volume"}
    missing_columns = sorted(required_columns.difference(df.columns))
    if missing_columns:
        raise ValueError(f"Bronze dataset is missing required columns: {missing_columns}")

    return df.select(*SILVER_COLUMNS)


def prepare_silver_dataframe(df_raw: DataFrame) -> DataFrame:
    df = normalize_columns(df_raw)

    if "symbol" in df.columns and "ticker" not in df.columns:
        df = df.withColumnRenamed("symbol", "ticker")

    df = df.withColumn("time", F.to_date("time"))
    for column in ["open", "high", "low", "close"]:
        df = df.withColumn(column, F.col(column).cast("double"))
    df = df.withColumn("volume", F.col("volume").cast("long"))

    df = df.dropna(subset=["ticker", "time"]).dropDuplicates(["ticker", "time"])

    all_dates_df = df.select("time").distinct()
    all_tickers_df = df.select("ticker").distinct()
    full_template = all_tickers_df.crossJoin(all_dates_df)

    df_joined = full_template.join(df, ["ticker", "time"], "left")
    window_spec = Window.partitionBy("ticker").orderBy("time").rowsBetween(Window.unboundedPreceding, 0)

    for column in ["open", "high", "low", "close"]:
        df_joined = df_joined.withColumn(column, F.last(F.col(column), ignorenulls=True).over(window_spec))

    df_final = (
        df_joined.withColumn("volume", F.coalesce(F.col("volume"), F.lit(0).cast("long")))
        .dropna(subset=["close"])
        .select(*SILVER_COLUMNS)
        .orderBy("ticker", "time")
    )

    return df_final


def run_processing(bronze_uri: Optional[str] = None, silver_output: Optional[str] = None, spark=None) -> str:
    bronze_uri = bronze_uri or get_default_bronze_hdfs_uri()
    silver_output = silver_output or get_default_silver_hdfs_uri()

    owns_spark = spark is None
    spark = spark or create_spark_session("VN30_Silver_Processing")

    try:
        LOGGER.info("Reading bronze dataset from %s", bronze_uri)
        df_raw = load_bronze_dataframe(spark, bronze_uri)

        LOGGER.info("Transforming bronze dataset into full-refresh silver output")
        df_silver = prepare_silver_dataframe(df_raw)

        LOGGER.info("Writing silver dataset to %s", silver_output)
        df_silver.write.mode("overwrite").parquet(silver_output)
        return silver_output
    finally:
        if owns_spark:
            spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the VN30 silver dataset from the bronze snapshot stored on HDFS."
    )
    parser.add_argument("--input", type=str, default=get_default_bronze_hdfs_uri())
    parser.add_argument("--output", type=str, default=get_default_silver_hdfs_uri())
    args = parser.parse_args()

    run_processing(bronze_uri=args.input, silver_output=args.output)


if __name__ == "__main__":
    main()
