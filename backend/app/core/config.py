from pathlib import Path

DATA_API_ROOT = Path("data") / "api"

API_V1_PREFIX = "/api/v1"
APP_NAME = "VN30 Dashboard API"
DEFAULT_CORS_ORIGINS = ["*"]


def get_repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def get_export_root() -> Path:
    return (get_repo_root() / DATA_API_ROOT).resolve()
