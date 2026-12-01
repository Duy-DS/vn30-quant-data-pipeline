from src.bronze.bootstrap_hdfs import bootstrap_to_hdfs


def test_bootstrap_to_hdfs_writes_csv_directory(tmp_path, spark):
    input_csv = tmp_path / "vn30_stock_data.csv"
    input_csv.write_text(
        (
            "time,open,high,low,close,volume,symbol\n"
            "2024-01-01,10,11,9,10,100,AAA\n"
            "2024-01-02,11,12,10,11,120,AAA\n"
        ),
        encoding="utf-8",
    )

    output_dir = tmp_path / "bronze_output"
    result = bootstrap_to_hdfs(local_input=str(input_csv), hdfs_output=str(output_dir), spark=spark)

    assert result == str(output_dir)
    assert output_dir.exists()

    df_bootstrapped = spark.read.option("header", True).csv(str(output_dir))
    assert df_bootstrapped.count() == 2
    assert set(df_bootstrapped.columns) == {"time", "open", "high", "low", "close", "volume", "symbol"}
