import os, threading
from flask import Flask, request
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
WEBAPP_URL = "https://vs-vip-bot.onrender.com"

app = Flask(__name__)

@app.route("/")
def home():
    return "VS VIP BOT IS LIVE ✅"

@app.route("/health")
def health():
    return "OK"

def tg(method, data):
    try:
        requests.post(f"{API}/{method}", json=data, timeout=10)
    except Exception as e:
        print("TG error:", e)

def send(chat_id, text, reply_markup=None):
    d = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        d["reply_markup"] = reply_markup
    tg("sendMessage", d)

def handle(update):
    try:
        if "message" in update:
            m = update["message"]
            chat_id = m["chat"]["id"]
            text = m.get("text", "")
            if text == "/start":
                kb = {"inline_keyboard": [[{"text": "🚀 Open VIP Mini App", "web_app": {"url": WEBAPP_URL}}]]}
                send(chat_id, "👋 <b>Welcome to VS VIP!</b>\n\nTap below to open the Mini App and upload your payment screenshot.", kb)
            elif "photo" in m:
                # Forward screenshot to admin
                file_id = m["photo"][-1]["file_id"]
                caption = f"📸 <b>New Payment Screenshot</b>\nFrom: @{m['from'].get('username','?')} (ID: {chat_id})\n\nApprove?"
                kb = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"approve_{chat_id}"}, {"text": "❌ Reject", "callback_data": f"reject_{chat_id}"}]]}
                tg("sendPhoto", {"chat_id": ADMIN_ID, "photo": file_id, "caption": caption, "parse_mode": "HTML", "reply_markup": kb})
                send(chat_id, "✅ Screenshot received! Waiting for admin approval...")
        if "callback_query" in update:
            cb = update["callback_query"]
            data = cb["data"]
            admin_chat = cb["message"]["chat"]["id"]
            if str(admin_chat) == str(ADMIN_ID):
                if data.startswith("approve_"):
                    user_id = data.split("_")[1]
                    send(user_id, "🎉 <b>PAYMENT APPROVED!</b>\n\nWelcome to VS VIP! Your access is activated.")
                    tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Approved ✅"})
                elif data.startswith("reject_"):
                    user_id = data.split("_")[1]
                    send(user_id, "❌ Payment not approved. Please contact @Gold_Trader_Leicon")
                    tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Rejected"})
    except Exception as e:
        print("Handle error:", e)

def poll():
    offset = 0
    print("Bot polling started...")
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 30}, timeout=35).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                handle(u)
        except Exception as e:
            print("Poll error:", e)

if __name__ == "__main__":
    threading.Thread(target=poll, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
