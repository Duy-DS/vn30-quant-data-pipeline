from datetime import date

from src.bronze.bootstrap_hdfs import bootstrap_to_hdfs
from src.silver.processing import prepare_silver_dataframe, run_processing


def test_prepare_silver_dataframe_deduplicates_and_forward_fills(spark):
    df_raw = spark.createDataFrame(
        [
            ("2024-01-01", 10.0, 11.0, 9.0, 10.0, 100, "AAA"),
            ("2024-01-03", 12.0, 13.0, 11.0, 12.0, 150, "AAA"),
            ("2024-01-03", 12.0, 13.0, 11.0, 12.0, 150, "AAA"),
            ("2024-01-01", 20.0, 21.0, 19.0, 20.0, 200, "BBB"),
            ("2024-01-02", 22.0, 23.0, 21.0, 22.0, 250, "BBB"),
        ],
        ["time", "open", "high", "low", "close", "volume", "symbol"],
    )

    df_silver = prepare_silver_dataframe(df_raw)
    rows = {(row["ticker"], row["time"]): row.asDict() for row in df_silver.collect()}

    assert len(rows) == 6
    assert rows[("AAA", date(2024, 1, 2))]["close"] == 10.0
    assert rows[("AAA", date(2024, 1, 2))]["volume"] == 0
    assert rows[("BBB", date(2024, 1, 3))]["close"] == 22.0
    assert rows[("BBB", date(2024, 1, 3))]["volume"] == 0
    assert all(row["close"] is not None for row in rows.values())


def test_run_processing_is_idempotent_for_same_snapshot(tmp_path, spark):
    input_csv = tmp_path / "vn30_stock_data.csv"
    input_csv.write_text(
        (
            "time,open,high,low,close,volume,symbol\n"
            "2024-01-01,10,11,9,10,100,AAA\n"
            "2024-01-03,12,13,11,12,150,AAA\n"
            "2024-01-01,20,21,19,20,200,BBB\n"
            "2024-01-02,22,23,21,22,250,BBB\n"
        ),
        encoding="utf-8",
    )

    bronze_dir = tmp_path / "bronze_output"
    silver_dir = tmp_path / "silver_output"

    bootstrap_to_hdfs(local_input=str(input_csv), hdfs_output=str(bronze_dir), spark=spark)
    run_processing(bronze_uri=str(bronze_dir), silver_output=str(silver_dir), spark=spark)
    first_count = spark.read.parquet(str(silver_dir)).count()

    run_processing(bronze_uri=str(bronze_dir), silver_output=str(silver_dir), spark=spark)
    second_count = spark.read.parquet(str(silver_dir)).count()

    assert first_count == second_count == 6
