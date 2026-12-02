import argparse
import logging
from typing import Dict, Optional

import pandas as pd
from pyspark.ml.feature import VectorAssembler
from pyspark.mllib.linalg.distributed import RowMatrix
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from src.core.pipeline_config import get_default_gold_outputs, get_default_gold_root_uri, get_default_silver_hdfs_uri
from src.core.spark_runtime import create_spark_session

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)


def calculate_features(df_silver):
    window_spec = Window.partitionBy("ticker").orderBy("time")

    df_returns = (
        df_silver.withColumn("prev_close", F.lag("close", 1).over(window_spec))
        .withColumn(
            "daily_return",
            F.round((F.col("close") - F.col("prev_close")) / F.col("prev_close"), 4),
        )
        .drop("prev_close")
        .dropna(subset=["daily_return"])
    )

    df_ticker_monthly_summary = (
        df_returns.withColumn("year", F.year("time"))
        .withColumn("month", F.month("time"))
        .groupBy("ticker", "year", "month")
        .agg(
            F.round(F.avg("close"), 2).alias("avg_close_price"),
            F.round(F.max("high") - F.min("low"), 2).alias("monthly_volatility_range"),
            F.round(F.avg("daily_return"), 4).alias("avg_daily_return"),
            F.sum("volume").cast("long").alias("total_volume"),
        )
        .orderBy("ticker", "year", "month")
    )

    df_market_daily_summary = (
        df_returns.groupBy("time")
        .agg(
            F.round(F.avg("close"), 2).alias("avg_close_price"),
            F.sum("volume").cast("long").alias("total_volume"),
            F.round(F.avg("daily_return"), 4).alias("avg_daily_return"),
            F.countDistinct("ticker").alias("ticker_count"),
        )
        .orderBy("time")
    )

    return df_returns, df_ticker_monthly_summary, df_market_daily_summary


def calculate_covariance_matrix(df_returns) -> pd.DataFrame:
    df_pivot = df_returns.groupBy("time").pivot("ticker").agg(F.first("daily_return")).na.fill(0)
    tickers = [column for column in df_pivot.columns if column != "time"]

    if not tickers:
        raise ValueError("Cannot compute covariance matrix without ticker return columns.")

    assembler = VectorAssembler(inputCols=tickers, outputCol="features")
    df_vector = assembler.transform(df_pivot).select("features")

    matrix = RowMatrix(df_vector.rdd.map(lambda row: row.features.toArray()))
    return pd.DataFrame(matrix.computeCovariance().toArray(), index=tickers, columns=tickers)


def run_analytics(silver_uri: Optional[str] = None, gold_root: Optional[str] = None, spark=None) -> Dict[str, str]:
    silver_uri = silver_uri or get_default_silver_hdfs_uri()
    output_paths = get_default_gold_outputs(gold_root or get_default_gold_root_uri())

    owns_spark = spark is None
    spark = spark or create_spark_session("VN30_Gold_Analytics")

    try:
        LOGGER.info("Reading silver dataset from %s", silver_uri)
        df_silver = spark.read.parquet(silver_uri)

        df_returns, df_ticker_monthly_summary, df_market_daily_summary = calculate_features(df_silver)

        LOGGER.info("Writing daily returns to %s", output_paths["returns"])
        df_returns.write.mode("overwrite").parquet(output_paths["returns"])

        LOGGER.info("Writing ticker-month summary to %s", output_paths["ticker_monthly_summary"])
        df_ticker_monthly_summary.write.mode("overwrite").parquet(output_paths["ticker_monthly_summary"])

        LOGGER.info("Writing market-daily summary to %s", output_paths["market_daily_summary"])
        df_market_daily_summary.write.mode("overwrite").parquet(output_paths["market_daily_summary"])

        LOGGER.info("Computing covariance matrix")
        df_covariance = calculate_covariance_matrix(df_returns)
        df_covariance_spark = spark.createDataFrame(
            df_covariance.reset_index().rename(columns={"index": "ticker"})
        )

        LOGGER.info("Writing covariance matrix to %s", output_paths["covariance_matrix"])
        df_covariance_spark.coalesce(1).write.mode("overwrite").option("header", True).csv(
            output_paths["covariance_matrix"]
        )

        return output_paths
    finally:
        if owns_spark:
            spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the VN30 gold datasets from the silver Parquet layer.")
    parser.add_argument("--input", type=str, default=get_default_silver_hdfs_uri())
    parser.add_argument("--gold-root", type=str, default=get_default_gold_root_uri())
    args = parser.parse_args()

    run_analytics(silver_uri=args.input, gold_root=args.gold_root)


if __name__ == "__main__":
    main()
