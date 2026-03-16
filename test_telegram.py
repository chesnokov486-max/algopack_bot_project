import os
import requests
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

url = f"https://api.telegram.org/bot{token}/sendMessage"
payload = {
    "chat_id": chat_id,
    "text": "TEST MESSAGE FROM ALGOPACK BOT"
}

resp = requests.post(url, json=payload, timeout=15)
print(resp.status_code)
print(resp.text)