import requests
import json
import time

# --- CẤU HÌNH ---
# Dán cái Webhook URL của kênh #🚀-pipeline-monitor vào đây
WEBHOOK_URL = "https://discord.com/api/webhooks/1468431504148402418/NgN5FYLPXsWx2DsFHWFSzRm3J36xYG3FavrNRDlEnhKbeeTI5AveTjHrOtPF_oAcMTss"

def send_alert(message, status="info"):
    """
    Gửi thông báo về Discord.
    status: "info" (màu xanh), "error" (màu đỏ), "warning" (màu vàng)
    """
    # Chọn màu cho đẹp (Embed Color)
    colors = {
        "info": 5763719,  # Xanh lá (Green)
        "error": 15548997, # Đỏ (Red)
        "warning": 16776960 # Vàng (Yellow)
    }
    
    # Cấu trúc tin nhắn Discord (Embed Message)
    data = {
        "embeds": [
            {
                "title": "🚀 Big Data Pipeline Report",
                "description": message,
                "color": colors.get(status, 5763719),
                "footer": {
                    "text": "System Architect: Leader • Status: Testing"
                },
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
            }
        ]
    }
    
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.post(WEBHOOK_URL, data=json.dumps(data), headers=headers)
        if response.status_code == 204:
            print("✅ Đã gửi tin nhắn sang Discord thành công!")
        else:
            print(f"❌ Lỗi gửi tin: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Lỗi kết nối: {e}")

if __name__ == "__main__":
    print("Đang test kết nối Discord...")
    send_alert("Chào anh em! Đây là tin nhắn test từ Python Code.", status="info")
    
    # Giả bộ code bị lỗi để test cảnh báo đỏ
    # send_alert("Cảnh báo! Hệ thống giả lập bị Crash!", status="error")