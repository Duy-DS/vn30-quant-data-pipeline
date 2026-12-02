import os
import time
import requests
from dotenv import load_dotenv

# Tìm file .env ở thư mục gốc (root) của dự án
_current_dir = os.path.dirname(os.path.abspath(__file__))
_root_dir = os.path.dirname(os.path.dirname(_current_dir))
_env_path = os.path.join(_root_dir, ".env")

load_dotenv(_env_path)

HEALTH_WEBHOOK_URL = os.getenv("HEALTH_WEBHOOK_URL")
API_URL = "http://localhost:8000/health"
CHECK_INTERVAL = 15


def send_notification(title, message, color_code):
    """Gửi thông báo tới Discord webhook."""
    if not HEALTH_WEBHOOK_URL:
        print("❌ [LỖI] HEALTH_WEBHOOK_URL không được nạp từ .env. Kiểm tra lại file .env!")
        return

    payload = {"embeds": [{"title": title, "description": message, "color": color_code}]}
    try:
        response = requests.post(HEALTH_WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
        print(f"✅ Notification sent: {title} (HTTP {response.status_code})")
    except requests.exceptions.HTTPError as e:
        print(f"❌ [LỖI HTTP] Discord trả về lỗi: {e} | Response: {e.response.text}")
    except requests.exceptions.ConnectionError as e:
        print(f"❌ [LỖI KẾT NỐI] Không thể kết nối tới Discord: {e}")
    except requests.exceptions.Timeout:
        print("❌ [LỖI TIMEOUT] Request tới Discord bị timeout sau 10 giây.")
    except Exception as e:
        print(f"❌ [LỖI KHÔNG XÁC ĐỊNH]: {e}")


def monitor_system():
    print(f"🕵️ Trạm gác khởi động! Mục tiêu: {API_URL}")

    # Gửi thông báo khởi động ngay lập tức để xác nhận kết nối
    send_notification(
        "🚀 Health Monitor Started",
        f"Bot giám sát API đã khởi động.\nĐang theo dõi: `{API_URL}`",
        3447003  # Màu xanh dương
    )

    # Trạng thái: "START", "OK", "404_ERROR", "DOWN"
    current_status = "START"

    while True:
        try:
            response = requests.get(API_URL, timeout=5)

            if response.status_code == 200:
                if current_status != "OK":
                    send_notification(
                        "✅ API Recovered",
                        f"`{API_URL}` đã hoạt động trở lại.",
                        65280  # Xanh lá
                    )
                    current_status = "OK"
                else:
                    print(f"✅ [{time.strftime('%H:%M:%S')}] API OK")

            elif response.status_code == 404:
                if current_status != "404_ERROR":
                    send_notification(
                        "⚠️ API 404 Not Found",
                        f"`{API_URL}` trả về 404.",
                        16776960  # Vàng
                    )
                    current_status = "404_ERROR"

            else:
                if current_status != "DOWN":
                    send_notification(
                        "❌ API Error",
                        f"`{API_URL}` trả về HTTP {response.status_code}.",
                        16711680  # Đỏ
                    )
                    current_status = "DOWN"

        except requests.exceptions.ConnectionError:
            if current_status != "DOWN":
                send_notification(
                    "🔴 API Unreachable",
                    f"Không thể kết nối tới `{API_URL}`. Server có thể đã sập.",
                    16711680  # Đỏ
                )
                current_status = "DOWN"
            print(f"❌ [{time.strftime('%H:%M:%S')}] API DOWN - không kết nối được")

        except Exception as e:
            print(f"❌ [LỖI MONITOR]: {e}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    monitor_system()
