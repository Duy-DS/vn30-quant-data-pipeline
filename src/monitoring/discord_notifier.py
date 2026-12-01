import argparse
import logging
from typing import Dict, Optional

from src.bronze.bootstrap_hdfs import bootstrap_to_hdfs
from src.core.pipeline_config import (
    get_default_bronze_hdfs_uri,
    get_default_gold_root_uri,
    get_default_silver_hdfs_uri,
    get_local_bronze_snapshot,
)
from src.core.utils import send_discord_report
from src.gold.analytics import run_analytics
from src.silver.processing import run_processing

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
LOGGER = logging.getLogger(__name__)


def looks_like_hdfs_error(error: Exception) -> bool:
    error_text = str(error).lower()
    return any(
        token in error_text
        for token in [
            "namenode",
            "connection refused",
            "unknownhostexception",
            "standbyexception",
            "filesystem closed",
            "failed on local exception",
        ]
    )


def start_pipeline(
    local_input: Optional[str] = None,
    bronze_output: Optional[str] = None,
    silver_output: Optional[str] = None,
    gold_root: Optional[str] = None,
) -> Dict[str, str]:
    local_input = local_input or get_local_bronze_snapshot()
    bronze_output = bronze_output or get_default_bronze_hdfs_uri()
    silver_output = silver_output or get_default_silver_hdfs_uri()
    gold_root = gold_root or get_default_gold_root_uri()

    try:
        LOGGER.info("Step 1/3 - Bootstrapping bronze snapshot to %s", bronze_output)
        bronze_uri = bootstrap_to_hdfs(local_input=local_input, hdfs_output=bronze_output)

        LOGGER.info("Step 2/3 - Building silver dataset at %s", silver_output)
        silver_uri = run_processing(bronze_uri=bronze_uri, silver_output=silver_output)

        LOGGER.info("Step 3/3 - Building gold datasets under %s", gold_root)
        gold_outputs = run_analytics(silver_uri=silver_uri, gold_root=gold_root)

        success_message = (
            "Pipeline completed successfully.\n"
            f"- Bronze: {bronze_uri}\n"
            f"- Silver: {silver_uri}\n"
            f"- Gold root: {gold_root}"
        )
        send_discord_report("success", success_message)

        return {"bronze": bronze_uri, "silver": silver_uri, **gold_outputs}

    except Exception as error:
        failure_message = f"Pipeline failed: {error}"
        if looks_like_hdfs_error(error):
            failure_message += (
                "\nStart the Docker stack first and run this script from the Jupyter container "
                "or another runtime that can resolve the Namenode hostname."
            )
        send_discord_report("error", failure_message)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the VN30 HDFS-first Spark pipeline.")
    parser.add_argument("--local-input", type=str, default=get_local_bronze_snapshot())
    parser.add_argument("--bronze-output", type=str, default=get_default_bronze_hdfs_uri())
    parser.add_argument("--silver-output", type=str, default=get_default_silver_hdfs_uri())
    parser.add_argument("--gold-root", type=str, default=get_default_gold_root_uri())
    args = parser.parse_args()

    start_pipeline(
        local_input=args.local_input,
        bronze_output=args.bronze_output,
        silver_output=args.silver_output,
        gold_root=args.gold_root,
    )


if __name__ == "__main__":
    main()
