import requests
import json
import time
from src.config import DISCORD_WEBHOOK_URL

def send_discord_alert(message, status="info"):
    """
    Gửi log về Discord. status: 'info', 'success', 'error'
    """
    if not DISCORD_WEBHOOK_URL:
        print(f"[LOCAL LOG] {message}")
        return

    colors = {
        "info": 3447003,    # Blue
        "success": 5763719, # Green
        "error": 15548997   # Red
    }
    
    payload = {
        "embeds": [{
            "title": "🚀 Big Data Pipeline Monitor",
            "description": message,
            "color": colors.get(status, 3447003),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            "footer": {"text": "Architecture by Leader"}
        }]
    }
    
    try:
        requests.post(DISCORD_WEBHOOK_URL, json=payload)
    except Exception as e:
        print(f"Lỗi gửi Discord: {e}")