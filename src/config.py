import os

# Cấu hình Discord (Lấy từ biến môi trường để bảo mật)
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

# Cấu hình Data Path (Chỉnh sửa tùy môi trường Local hay HDFS)
INPUT_PATH = "data/raw/sample.csv"
OUTPUT_PATH = "data/processed/result"