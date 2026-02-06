import requests
import time
import config

def send_discord_alert(message, status="info", metrics=None):
    if not config.DISCORD_WEBHOOK_URL:
        print(f"[LOCAL LOG] {message}")
        return

    colors = {
        "info": 3447003,    # Blue
        "success": 5763719, # Green
        "error": 15548997   # Red
    }
    
    # Tạo cấu trúc Embed chuyên nghiệp
    embed = {
        "title": "📊 Pipeline Operational Report",
        "description": message,
        "color": colors.get(status, 3447003),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "fields": [],
        "footer": {"text": "System: PySpark Cluster Mode"}
    }

    # Nếu có metrics, bot sẽ tự động tạo các cột thông số (GitHub App không có cái này)
    if metrics:
        for key, value in metrics.items():
            embed["fields"].append({
                "name": key,
                "value": f"`{value}`",
                "inline": True
            })

    payload = {"embeds": [embed]}
    
    try:
        response = requests.post(config.DISCORD_WEBHOOK_URL, json=payload)
        if response.status_code != 204:
            print(f"-> Gửi thất bại: {response.text}")
    except Exception as e:
        print(f"🚨 Lỗi kết nối Discord: {e}")