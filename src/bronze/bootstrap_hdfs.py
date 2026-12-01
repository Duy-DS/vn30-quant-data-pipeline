import argparse
import logging
import os
from pathlib import Path
from typing import Optional

from src.core.pipeline_config import get_default_bronze_hdfs_uri, get_local_bronze_snapshot
from src.core.pipeline_schema import BRONZE_SCHEMA
from src.core.spark_runtime import create_spark_session

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
LOGGER = logging.getLogger(__name__)


def bootstrap_to_hdfs(
    local_input: Optional[str] = None, hdfs_output: Optional[str] = None, spark=None
) -> str:
    local_input = local_input or get_local_bronze_snapshot()
    hdfs_output = hdfs_output or get_default_bronze_hdfs_uri()

    if not os.path.exists(local_input):
        raise FileNotFoundError(f"Bronze snapshot not found: {local_input}")

    owns_spark = spark is None
    spark = spark or create_spark_session("VN30_Bronze_Bootstrap")

    try:
        local_uri = f"file://{Path(local_input).resolve().as_posix()}"
        LOGGER.info("Loading local bronze snapshot from %s", local_uri)
        bronze_df = (
            spark.read.option("header", True).schema(BRONZE_SCHEMA).csv(local_uri)
        )

        LOGGER.info("Writing bronze snapshot to %s", hdfs_output)
        bronze_df.coalesce(1).write.mode("overwrite").option("header", True).csv(
            hdfs_output
        )
        return hdfs_output
    finally:
        if owns_spark:
            spark.stop()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bootstrap the local VN30 bronze snapshot to HDFS."
    )
    parser.add_argument("--local-input", type=str, default=get_local_bronze_snapshot())
    parser.add_argument(
        "--hdfs-output", type=str, default=get_default_bronze_hdfs_uri()
    )
    args = parser.parse_args()

    bootstrap_to_hdfs(local_input=args.local_input, hdfs_output=args.hdfs_output)


if __name__ == "__main__":
    main()
