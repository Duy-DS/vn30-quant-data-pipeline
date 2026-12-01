from src.core.pipeline_config import (
    get_default_bronze_hdfs_uri,
    get_default_gold_outputs,
    get_default_silver_hdfs_uri,
    join_storage_path,
)


def test_join_storage_path_supports_local_paths():
    joined = join_storage_path("data", "silver", "vn30_silver_data")
    assert joined.endswith("data\\silver\\vn30_silver_data") or joined.endswith("data/silver/vn30_silver_data")


def test_join_storage_path_supports_hdfs_uris():
    joined = join_storage_path("hdfs://namenode:9000/stock-portfolio", "gold", "vn30_market_daily_summary")
    assert joined == "hdfs://namenode:9000/stock-portfolio/gold/vn30_market_daily_summary"


def test_default_hdfs_paths_share_same_namespace():
    bronze_uri = get_default_bronze_hdfs_uri()
    silver_uri = get_default_silver_hdfs_uri()
    gold_outputs = get_default_gold_outputs()

    assert bronze_uri.startswith("hdfs://namenode:9000/stock-portfolio/")
    assert silver_uri.startswith("hdfs://namenode:9000/stock-portfolio/")
    assert gold_outputs["market_daily_summary"].startswith("hdfs://namenode:9000/stock-portfolio/")
