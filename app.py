import os, threading
from flask import Flask, request, jsonify
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)

HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>body{font-family:sans-serif;background:#0f0f1a;color:#fff;padding:20px;text-align:center}
.card{background:#1e1e2e;padding:20px;border-radius:16px;margin:12px 0}
button{background:#f5c518;color:#000;border:0;padding:14px 24px;border-radius:12px;font-weight:800;width:100%;font-size:16px}
select,input{width:100%;padding:12px;border-radius:10px;border:0;margin:8px 0;background:#2a2a3a;color:#fff}
.plan{border:2px solid #333;padding:12px;border-radius:12px;margin:8px 0;cursor:pointer}
.plan.sel{border-color:#f5c518;background:#2a2a00}
</style></head><body>
<h1>🌟 VS VIP 🌟</h1><p>Gold Trader Leicon | Premium Signals</p>
<div class="card"><h3>Choose Plan</h3>
<div class="plan sel" onclick="sel(this,'Weekly - $25')">Weekly - $25</div>
<div class="plan" onclick="sel(this,'Monthly - $70')">Monthly - $70</div>
<div class="plan" onclick="sel(this,'Lifetime - $200')">Lifetime - $200</div>
<p>Pay to: <b>MTN MoMo 077XXXXXXX - Leicon</b><br>Or USDT TRC20 - ask in chat</p>
</div>
<div class="card"><h3>Upload Payment Screenshot</h3>
<input type="text" id="name" placeholder="Your Telegram @username">
<input type="file" id="file" accept="image/*">
<button onclick="send()">📤 Send Screenshot for Approval</button>
<p id="msg"></p></div>
<script>
let plan='Weekly - $25';
function sel(el,p){plan=p;document.querySelectorAll('.plan').forEach(x=>x.classList.remove('sel'));el.classList.add('sel')}
Telegram.WebApp.ready(); Telegram.WebApp.expand();
async function send(){
 let f=document.getElementById('file').files[0];
 if(!f){document.getElementById('msg').innerText='❌ Please choose screenshot first';return}
 let fd=new FormData(); fd.append('photo',f); fd.append('plan',plan); fd.append('name',document.getElementById('name').value);
 document.getElementById('msg').innerText='⏳ Sending...';
 let r=await fetch('/upload',{method:'POST',body:fd}); let j=await r.json();
 document.getElementById('msg').innerText=j.ok?'✅ Sent! Wait for approval in Telegram.':'❌ Failed, try again';
}
</script></body></html>
"""

@app.route("/")
def home():
    return HTML

@app.route("/upload", methods=["POST"])
def upload():
    try:
        photo = request.files.get("photo")
        plan = request.form.get("plan", "")
        name = request.form.get("name", "")
        caption = f"📸 <b>New Payment</b>\nPlan: {plan}\nFrom: {name}"
        kb = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"approve_web"}, {"text": "❌ Reject", "callback_data": "reject_web"}]]}
        # We need user id - for web upload we ask admin to reply manually, store caption
        r = requests.post(f"{API}/sendPhoto", data={"chat_id": ADMIN_ID, "caption": caption, "parse_mode": "HTML", "reply_markup": __import__("json").dumps(kb)}, files={"photo": (photo.filename, photo.read())}, timeout=20)
        print("Upload result:", r.text)
        return jsonify({"ok": True})
    except Exception as e:
        print("Upload error:", e)
        return jsonify({"ok": False})

def tg(method, data):
    try: requests.post(f"{API}/{method}", json=data, timeout=10)
    except Exception as e: print(e)

def send(chat_id, text, kb=None):
    d = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if kb: d["reply_markup"] = kb
    tg("sendMessage", d)

def handle(update):
    try:
        if "message" in update:
            m = update["message"]; chat_id = m["chat"]["id"]; text = m.get("text", "")
            if text == "/start":
                kb = {"inline_keyboard": [[{"text": "🚀 Open VIP Mini App", "web_app": {"url": "https://vs-vip-bot.onrender.com"}}]]}
                send(chat_id, "👋 <b>Welcome to VS VIP!</b>\n\nTap below to choose plan & upload payment screenshot.", kb)
            elif "photo" in m:
                file_id = m["photo"][-1]["file_id"]
                kb = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"approve_{chat_id}"}, {"text": "❌ Reject", "callback_data": f"reject_{chat_id}"}]]}
                requests.post(f"{API}/sendPhoto", json={"chat_id": ADMIN_ID, "photo": file_id, "caption": f"📸 Payment from @{m['from'].get('username','?')} (ID: {chat_id})", "parse_mode": "HTML", "reply_markup": kb}, timeout=10)
                send(chat_id, "✅ Screenshot received! Waiting for approval...")
        if "callback_query" in update:
            cb = update["callback_query"]; data = cb["data"]
            if data.startswith("approve_"):
                uid = data.split("_")[1]
                if uid != "web":
                    send(uid, "🎉 <b>PAYMENT APPROVED!</b>\n\nWelcome to VS VIP! ✅")
                tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Approved ✅"})
            elif data.startswith("reject_"):
                uid = data.split("_")[1]
                if uid != "web":
                    send(uid, "❌ Payment not approved. Contact @Gold_Trader_Leicon")
                tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Rejected"})
    except Exception as e: print("Handle:", e)

def poll():
    offset = 0
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 30}, timeout=35).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1; handle(u)
        except Exception as e: print("Poll:", e)

if __name__ == "__main__":
    threading.Thread(target=poll, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
