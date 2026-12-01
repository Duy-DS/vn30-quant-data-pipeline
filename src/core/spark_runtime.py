import os
from typing import Optional
from urllib.parse import urlparse

from pyspark.sql import SparkSession

from src.core.pipeline_config import get_hdfs_base_uri, get_spark_master


def create_spark_session(app_name: str, master: Optional[str] = None) -> SparkSession:
    builder = (
        SparkSession.builder.appName(app_name)
        .config("spark.driver.memory", os.getenv("SPARK_DRIVER_MEMORY", "2g"))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", os.getenv("SPARK_SQL_SHUFFLE_PARTITIONS", "8"))
    )

    selected_master = master or get_spark_master()
    if selected_master:
        builder = builder.master(selected_master)

    hdfs_base_uri = get_hdfs_base_uri()
    if "://" in hdfs_base_uri:
        parsed = urlparse(hdfs_base_uri)
        default_fs = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else hdfs_base_uri
        builder = builder.config("spark.hadoop.fs.defaultFS", default_fs)

    return builder.getOrCreate()
