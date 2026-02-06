import os
import requests
import json
import time
import subprocess
import sys
import argparse

# Cấu hình Discord (Lấy từ biến môi trường để bảo mật)
# Webhook cho PySpark Pipeline Monitor
SPARK_WEBHOOK_URL = "https://discord.com/api/webhooks/1468431504148402418/NgN5FYLPXsWx2DsFHWFSzRm3J36xYG3FavrNRDlEnhKbeeTI5AveTjHrOtPF_oAcMTss"

# Webhook cho GitHub CI/CD Watcher (Tự tạo)
GITHUB_WEBHOOK_URL = "https://discord.com/api/webhooks/1468431504148402418/NgN5FYLPXsWx2DsFHWFSzRm3J36xYG3FavrNRDlEnhKbeeTI5AveTjHrOtPF_oAcMTss"

# Cấu hình Data Path (Chỉnh sửa tùy môi trường Local hay HDFS)
INPUT_PATH = "data/raw/sample.csv"
OUTPUT_PATH = "data/processed/result"

def get_git_branch():
    try:
        # Lấy tên branch hiện tại
        branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"]).decode("utf-8").strip()
        return branch
    except Exception:
        return "Unknown Branch"

def get_commit_message():
    try:
        # Lấy commit message mới nhất
        message = subprocess.check_output(["git", "log", "-1", "--pretty=%B"]).decode("utf-8").strip()
        return message
    except Exception:
        return "No commit message"

def send_github_webhook(status="success", context="CI/CD Pipeline"):
    """
    Gửi thông báo về Discord cho GitHub Webhook.
    status: "success", "failure", "warning"
    """
    if not GITHUB_WEBHOOK_URL:
        print("Github Webhook URL not found")
        return

    colors = {
        "success": 5763719,  # Xanh lá (Green)
        "failure": 15548997, # Đỏ (Red)
        "warning": 16776960  # Vàng (Yellow)
    }

    branch = get_git_branch()
    commit_msg = get_commit_message()
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
    
    status_emoji = "✅" if status == "success" else "❌" if status == "failure" else "⚠️"
    
    embed = {
        "title": f"{status_emoji} {context} Notification",
        "description": f"**Status:** {status.upper()}\n**Branch:** `{branch}`\n**Message:** {commit_msg}",
        "color": colors.get(status, 5763719),
        "fields": [
            {
                "name": "📅 Time",
                "value": f"`{timestamp}`",
                "inline": True
            },
            {
                "name": "🛠 Repository",
                "value": "BigData_Final_PJ", # Có thể thay bằng biến động nếu cần
                "inline": True
            }
        ],
        "footer": {
            "text": "GitHub Watcher • CI/CD System"
        },
        "timestamp": timestamp
    }
    
    data = {"embeds": [embed]}
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.post(GITHUB_WEBHOOK_URL, data=json.dumps(data), headers=headers)
        if response.status_code == 204:
            print("✅ GitHub Webhook sent successfully!")
        else:
            print(f"❌ Failed to send GitHub Webhook: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send Discord Notification")
    parser.add_argument("--status", type=str, default="success", help="Status of the pipeline (success/failure)")
    parser.add_argument("--context", type=str, default="CI/CD Pipeline", help="Context of the notification")
    
    args = parser.parse_args()
    send_github_webhook(status=args.status, context=args.context)
