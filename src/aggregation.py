from pyspark.sql import functions as F
from pyspark.sql.window import Window
import pandas as pd
import time


def aggregate_data(df):
    """
    Transform cleaned Spark DataFrame (long format) into wide-format Pandas DataFrame
    for Markowitz Optimization.

    Input Spark DF expected columns:
      - time: string/date/timestamp
      - ticker: string
      - close: numeric

    Output:
      - pd.DataFrame with index = date (ascending),
        columns = tickers, values = close (filled).
    """
    print("   [Aggregation] Transforming data to Wide Format using native PySpark...")

    required_cols = {"time", "ticker", "close"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"[Aggregation] Missing required columns: {missing}. Available: {df.columns}")

    # 1) Normalize types
    df2 = (
        df.select("time", "ticker", "close")
          .withColumn("time", F.to_timestamp("time"))
          .withColumn("date", F.to_date("time"))
          .withColumn("close", F.col("close").cast("double"))
          .dropna(subset=["date", "ticker", "close"])
    )

    # Logging tickers (safe because tickers are small set like VN30)
# Logging tickers (safe because tickers are small set like VN30)
    tickers = (
        df2.select("ticker")
            .distinct()
            .orderBy("ticker")
            .rdd.map(lambda r: r[0])
            .collect()
    )

    print(f"   [Aggregation] Distinct tickers in input: {len(tickers)}")
    print(f"   [Aggregation] Tickers: {', '.join(tickers)}")

    # 2) Reduce to 1 row per (date, ticker): take last close of the day
    w_day = Window.partitionBy("ticker", "date").orderBy(F.col("time").desc())
    df_daily = (
        df2.withColumn("rn", F.row_number().over(w_day))
           .filter(F.col("rn") == 1)
           .select("date", "ticker", "close")
    )

    # 3) Pivot to wide format
    df_wide_spark = (
        df_daily.groupBy("date")
                .pivot("ticker")
                .agg(F.last("close"))
                .orderBy("date")
    )

    ticker_cols = [c for c in df_wide_spark.columns if c != "date"]
    print(f"   [Aggregation] Ticker columns after pivot: {len(ticker_cols)}")
    if len(ticker_cols) < 25:
        print("   [Aggregation][WARN] Low number of tickers after pivot. Check data folder completeness or ticker extraction.")

    if len(ticker_cols) == 0:
        raise ValueError("[Aggregation] No ticker columns after pivot. Cannot proceed to optimization.")

    # 4) Forward fill, then backfill
    w_ffill = Window.orderBy("date").rowsBetween(Window.unboundedPreceding, 0)
    for c in ticker_cols:
        df_wide_spark = df_wide_spark.withColumn(c, F.last(F.col(c), ignorenulls=True).over(w_ffill))

    w_bfill = Window.orderBy("date").rowsBetween(0, Window.unboundedFollowing)
    for c in ticker_cols:
        df_wide_spark = df_wide_spark.withColumn(c, F.first(F.col(c), ignorenulls=True).over(w_bfill))

    # 5) Convert to Pandas at the end
    pdf = df_wide_spark.toPandas().set_index("date").sort_index()
    pdf = pdf.apply(pd.to_numeric, errors="coerce")

    null_ratio = pdf.isna().mean().mean()
    print(f"   [Aggregation] Avg missing ratio after fill: {null_ratio:.4%}")
    print(f"   [Aggregation] Wide Matrix Shape: {pdf.shape}")

    return pdf