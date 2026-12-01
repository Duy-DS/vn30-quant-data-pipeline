import os
import requests
from dotenv import load_dotenv

# Load biến môi trường từ file .env ở root dự án
load_dotenv()

DATA_WEBHOOK_URL = os.getenv("DATA_WEBHOOK_URL")


def send_discord_report(status, message):
    """
    Gửi thông báo trạng thái dữ liệu ra Discord
    """
    if not DATA_WEBHOOK_URL:
        print("❌ [LỖI] DATA_WEBHOOK_URL không được nạp từ .env. Kiểm tra lại file .env!")
        return

    emoji = "✅" if status == "success" else "❌"
    color = 65280 if status == "success" else 16711680  # Xanh lá hoặc Đỏ

    payload = {
        "embeds": [{
            "title": f"{emoji} Data Pipeline Report",
            "description": message,
            "color": color
        }]
    }

    try:
        response = requests.post(DATA_WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
        print(f"✅ Đã gửi Discord thành công! (HTTP {response.status_code})")
    except requests.exceptions.HTTPError as e:
        print(f"❌ [LỖI HTTP] Discord trả về lỗi: {e} | Response: {e.response.text}")
    except requests.exceptions.ConnectionError as e:
        print(f"❌ [LỖI KẾT NỐI] Không thể kết nối tới Discord: {e}")
    except requests.exceptions.Timeout:
        print("❌ [LỖI TIMEOUT] Request tới Discord bị timeout sau 10 giây.")
    except Exception as e:
        print(f"❌ [LỖI KHÔNG XÁC ĐỊNH]: {e}")
