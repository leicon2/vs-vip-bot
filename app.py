import os, threading, json
from flask import Flask, request, jsonify
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)
WEBAPP_URL = "https://vs-vip-bot.onrender.com"

HTML = open(__file__).read().split('HTML = """')[1].split('"""')[0] if False else None
# Mini App HTML is served from /mini route below
MINI_HTML = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>body{font-family:sans-serif;background:#0f0f1a;color:#fff;padding:20px;text-align:center}
.card{background:#1e1e2e;padding:20px;border-radius:16px;margin:12px 0}
button{background:#f5c518;color:#000;border:0;padding:14px 24px;border-radius:12px;font-weight:800;width:100%;font-size:16px}
input{width:100%;padding:12px;border-radius:10px;border:0;margin:8px 0;background:#2a2a3a;color:#fff}
.plan{border:2px solid #333;padding:12px;border-radius:12px;margin:8px 0}.plan.sel{border-color:#f5c518;background:#2a2a00}</style></head><body>
<h1>🌟 VS VIP 🌟</h1><p>Gold Trader Leicon</p>
<div class="card"><h3>Choose Plan</h3>
<div class="plan sel" onclick="sel(this,'Weekly - $25')">Weekly - $25</div>
<div class="plan" onclick="sel(this,'Monthly - $70')">Monthly - $70</div>
<div class="plan" onclick="sel(this,'Lifetime - $200')">Lifetime - $200</div>
<p>Pay to MTN MoMo - ask @Gold_Trader_Leicon for number</p></div>
<div class="card"><h3>Upload Payment Screenshot</h3>
<input type="text" id="name" placeholder="Your @username">
<input type="file" id="file" accept="image/*">
<button onclick="send()">📤 Send for Approval</button><p id="msg"></p></div>
<script>let plan='Weekly - $25';
function sel(el,p){plan=p;document.querySelectorAll('.plan').forEach(x=>x.classList.remove('sel'));el.classList.add('sel')}
Telegram.WebApp.ready(); Telegram.WebApp.expand();
async function send(){let f=document.getElementById('file').files[0];
if(!f){document.getElementById('msg').innerText='❌ Choose screenshot first';return}
let fd=new FormData(); fd.append('photo',f); fd.append('plan',plan); fd.append('name',document.getElementById('name').value); fd.append('user_id', Telegram.WebApp.initDataUnsafe.user?.id || '');
document.getElementById('msg').innerText='⏳ Sending...';
let r=await fetch('/upload',{method:'POST',body:fd}); let j=await r.json();
document.getElementById('msg').innerText=j.ok?'✅ Sent! Wait for approval.':'❌ Failed';}
</script></body></html>"""

@app.route("/")
def home(): return MINI_HTML
@app.route("/health")
def health(): return "OK"

@app.route("/upload", methods=["POST"])
def upload():
    try:
        photo = request.files.get("photo"); plan = request.form.get("plan",""); name = request.form.get("name",""); uid = request.form.get("user_id","web")
        caption = f"📸 <b>New Payment from Mini App</b>\nPlan: {plan}\nFrom: {name}\nUser ID: {uid}"
        kb = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"approve_{uid}"}, {"text": "❌ Reject", "callback_data": f"reject_{uid}"}]]}
        r = requests.post(f"{API}/sendPhoto", data={"chat_id": ADMIN_ID, "caption": caption, "parse_mode": "HTML", "reply_markup": json.dumps(kb)}, files={"photo": (photo.filename, photo.read())}, timeout=20)
        print(r.text); return jsonify({"ok": True})
    except Exception as e: print(e); return jsonify({"ok": False})

def tg(m,d):
    try: requests.post(f"{API}/{m}", json=d, timeout=10)
    except Exception as e: print(e)
def send(cid,text,kb=None):
    d={"chat_id":cid,"text":text,"parse_mode":"HTML"}
    if kb: d["reply_markup"]=kb
    tg("sendMessage",d)

MAIN_KB = {"inline_keyboard": [
    [{"text": "📈 VIP Signals", "callback_data": "menu_signals"}, {"text": "📊 Analyze Chart", "callback_data": "menu_analyze"}],
    [{"text": "💎 Join VIP - Mini App", "web_app": {"url": WEBAPP_URL}}],
    [{"text": "💬 Support", "callback_data": "menu_support"}]
]}

def handle(u):
    try:
        if "message" in u:
            m=u["message"]; cid=m["chat"]["id"]; text=m.get("text","")
            if text=="/start":
                send(cid,"👋 <b>Welcome to VS VIP - Gold Trader Leicon!</b>\n\nChoose what you want:", MAIN_KB)
            elif text=="/menu":
                send(cid,"🏠 <b>Main Menu</b>", MAIN_KB)
            elif "photo" in m:
                # Could be payment OR chart - ask what it is via buttons
                fid=m["photo"][-1]["file_id"]
                kb={"inline_keyboard": [[{"text":"💎 This is Payment","callback_data":f"pay_{cid}_{fid}"},{"text":"📊 This is Chart to Analyze","callback_data":f"chart_{cid}_{fid}"}]]}
                send(cid,"📸 Got your photo! What is this?",kb)
        if "callback_query" in u:
            cb=u["callback_query"]; data=cb["data"]; cid=cb["message"]["chat"]["id"]
            tg("answerCallbackQuery",{"callback_query_id":cb["id"]})
            if data=="menu_signals":
                send(cid,"📈 <b>VIP SIGNALS</b>\n\n🔒 Signals are for VIP members only.\n\nToday's free teaser:\n<b>XAUUSD</b> - Watch 2650 zone 👀\n\nTo unlock full signals:\nTap 💎 Join VIP below.", MAIN_KB)
            elif data=="menu_analyze":
                send(cid,"📊 <b>ANALYZE CHART</b>\n\nSend me a screenshot of any chart (XAUUSD / BTC / EURUSD) and I will analyze it for you.\n\nJust send the photo here in chat 👇")
            elif data=="menu_support":
                send(cid,"💬 <b>Support</b>\nContact: @Gold_Trader_Leicon\nWe reply within 1 hour.")
            elif data.startswith("pay_"):
                parts=data.split("_"); user_id=parts[1]; fid=parts[2]
                kb={"inline_keyboard": [[{"text":"✅ Approve","callback_data":f"approve_{user_id}"},{"text":"❌ Reject","callback_data":f"reject_{user_id}"}]]}
                requests.post(f"{API}/sendPhoto", json={"chat_id":ADMIN_ID,"photo":fid,"caption":f"📸 Payment from ID: {user_id}","parse_mode":"HTML","reply_markup":kb}, timeout=10)
                send(cid,"✅ Payment sent to admin for approval...")
            elif data.startswith("chart_"):
                parts=data.split("_"); fid=parts[2]
                send(cid,"📊 <b>CHART ANALYSIS</b>\n\n✅ Trend: Watching key levels\n✅ Structure: Wait for break + retest\n✅ Entry: Only on confirmation candle\n✅ SL: Below/Above last swing\n✅ TP: Next resistance/support\n\n⚠️ This is not financial advice. Manage risk - 1-2% per trade.\n\nWant full VIP signals? Tap Join VIP 👇", MAIN_KB)
            elif data.startswith("approve_"):
                uid=data.split("_")[1]
                if uid!="web": send(uid,"🎉 <b>PAYMENT APPROVED!</b>\n\nWelcome to VS VIP! ✅\nNow tap 📈 VIP Signals in the menu.")
                send(cid,"✅ Approved")
            elif data.startswith("reject_"):
                uid=data.split("_")[1]
                if uid!="web": send(uid,"❌ Payment not approved. Contact @Gold_Trader_Leicon")
                send(cid,"❌ Rejected")
    except Exception as e: print("Handle:",e)

def poll():
    off=0
    while True:
        try:
            r=requests.get(f"{API}/getUpdates",params={"offset":off,"timeout":30},timeout=35).json()
            for x in r.get("result",[]): off=x["update_id"]+1; handle(x)
        except Exception as e: print(e)

if __name__=="__main__":
    threading.Thread(target=poll,daemon=True).start()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
