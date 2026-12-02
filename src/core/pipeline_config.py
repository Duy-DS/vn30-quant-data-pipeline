import os
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlparse, urlunparse

DEFAULT_HDFS_BASE_URI = "hdfs://namenode:9000"
DEFAULT_HDFS_PROJECT_ROOT = "/stock-portfolio"


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_local_bronze_snapshot() -> str:
    return str(get_project_root() / "data" / "bronze" / "vn30_stock_data.csv")


def get_local_api_export_root() -> str:
    return str(get_project_root() / "data" / "api")


def get_hdfs_base_uri() -> str:
    return os.getenv("HDFS_BASE_URI", DEFAULT_HDFS_BASE_URI).rstrip("/")


def get_hdfs_project_root() -> str:
    project_root = os.getenv("HDFS_PROJECT_ROOT", DEFAULT_HDFS_PROJECT_ROOT).strip()
    if not project_root:
        project_root = DEFAULT_HDFS_PROJECT_ROOT
    if not project_root.startswith("/"):
        project_root = f"/{project_root}"
    return project_root.rstrip("/")


def get_spark_master() -> Optional[str]:
    spark_master = os.getenv("SPARK_MASTER", "").strip()
    return spark_master or None


def is_uri_path(path: str) -> bool:
    return "://" in path


def join_storage_path(base: str, *parts: str) -> str:
    cleaned_parts = [str(part).strip().strip("/\\") for part in parts if str(part).strip()]

    if is_uri_path(base):
        parsed = urlparse(base)
        base_path = parsed.path.rstrip("/")
        segments = [segment for segment in [base_path.strip("/"), *cleaned_parts] if segment]
        joined_path = "/" + "/".join(segments) if segments else "/"
        return urlunparse((parsed.scheme, parsed.netloc, joined_path, "", "", ""))

    path = Path(base)
    for part in cleaned_parts:
        path = path / part
    return str(path)


def get_hdfs_project_uri() -> str:
    return join_storage_path(get_hdfs_base_uri(), get_hdfs_project_root().lstrip("/"))


def get_default_bronze_hdfs_uri() -> str:
    return join_storage_path(get_hdfs_project_uri(), "bronze", "vn30_stock_data")


def get_default_silver_hdfs_uri() -> str:
    return join_storage_path(get_hdfs_project_uri(), "silver", "vn30_silver_data")


def get_default_gold_root_uri() -> str:
    return join_storage_path(get_hdfs_project_uri(), "gold")


def get_default_gold_outputs(gold_root: Optional[str] = None) -> Dict[str, str]:
    root = gold_root or get_default_gold_root_uri()
    return {
        "returns": join_storage_path(root, "vn30_daily_returns"),
        "ticker_monthly_summary": join_storage_path(root, "vn30_ticker_monthly_summary"),
        "market_daily_summary": join_storage_path(root, "vn30_market_daily_summary"),
        "covariance_matrix": join_storage_path(root, "vn30_covariance_matrix"),
    }
