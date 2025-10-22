import os
import requests
from flask import Flask, request
from telegram import Update, Bot
from telegram.ext import Dispatcher, CommandHandler, CallbackContext, CallbackQueryHandler

# ------------------------------
# CONFIGURATION
# ------------------------------
BOT_TOKEN = os.environ.get("8215313956:AAGjohGolBP0qHrAQma3M1Q0a7tcegMMUR4")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")  # e.g., https://your-repl-name.username.repl.co
API_URL = "http://ifsc.razorpay.com/"
LOG_FILE = "ifsc_osint_log.csv"

bot = Bot(token=BOT_TOKEN)
app = Flask(__name__)
dispatcher = Dispatcher(bot, None, workers=0)

# ------------------------------
# HELPER FUNCTIONS
# ------------------------------
def format_ifsc_data(data, user, ifsc):
    imps = "✅" if data.get("IMPS") else "❌"
    neft = "✅" if data.get("NEFT") else "❌"
    rtgs = "✅" if data.get("RTGS") else "❌"
    upi = "✅" if data.get("UPI") else "❌"
    
    username = f"@{user.username}" if user.username else "N/A"
    
    text = (
        f"🕵️‍♂️ <b>IFSC Business Report</b>\n"
        f"👤 User: {username}\n"
        f"🆔 User ID: <code>{user.id}</code>\n"
        f"🏦 Bank: {data.get('BANK', 'N/A')}\n"
        f"🏛️ Branch: {data.get('BRANCH', 'N/A')}\n"
        f"📍 Address: {data.get('ADDRESS', 'N/A')}\n"
        f"💳 IFSC: <code>{data.get('IFSC', 'N/A')}</code>\n"
        f"💰 Payment Systems: IMPS:{imps}, NEFT:{neft}, RTGS:{rtgs}, UPI:{upi}\n"
    )
    return text

def log_to_csv(user, ifsc, data):
    import csv
    from datetime import datetime
    headers = ["timestamp", "user_id", "username", "ifsc", "bank", "branch", "city", "state"]
    try:
        with open(LOG_FILE, "x", newline='', encoding="utf-8") as f:
            csv.writer(f).writerow(headers)
    except FileExistsError:
        pass
    with open(LOG_FILE, "a", newline='', encoding="utf-8") as f:
        csv.writer(f).writerow([
            datetime.now().isoformat(),
            user.id,
            user.username,
            ifsc,
            data.get("BANK", ""),
            data.get("BRANCH", ""),
            data.get("CITY", ""),
            data.get("STATE", "")
        ])

# ------------------------------
# COMMANDS
# ------------------------------
def start(update: Update, context: CallbackContext):
    update.message.reply_text(
        "👋 Welcome to IFSC Business Bot!\n\n"
        "Commands:\n"
        "/ifsc <IFSC> - Get IFSC details\n"
        "/help - Show commands"
    )

def help_command(update: Update, context: CallbackContext):
    update.message.reply_text(
        "Business Bot Commands:\n"
        "/start - Welcome message\n"
        "/ifsc <IFSC> - Lookup IFSC code\n"
        "/help - Show this message"
    )

def ifsc_command(update: Update, context: CallbackContext):
    if len(context.args) != 1:
        update.message.reply_text("❌ Usage: /ifsc <IFSC_CODE>")
        return
    ifsc_code = context.args[0].upper()
    try:
        res = requests.get(f"{API_URL}{ifsc_code}", timeout=10)
        if res.status_code == 200:
            data = res.json()
            text = format_ifsc_data(data, update.effective_user, ifsc_code)
            update.message.reply_text(text, parse_mode="HTML")
            log_to_csv(update.effective_user, ifsc_code, data)
        else:
            update.message.reply_text("❌ IFSC not found or invalid.")
    except Exception as e:
        update.message.reply_text(f"⚠️ Error: {e}")

# ------------------------------
# WEBHOOK ROUTE
# ------------------------------
dispatcher.add_handler(CommandHandler("start", start))
dispatcher.add_handler(CommandHandler("help", help_command))
dispatcher.add_handler(CommandHandler("ifsc", ifsc_command))

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    update = Update.de_json(request.get_json(force=True), bot)
    dispatcher.process_update(update)
    return "ok"

@app.route("/")
def index():
    return "IFSC Business Bot is running!"

def set_webhook():
    bot.set_webhook(f"{WEBHOOK_URL}/{BOT_TOKEN}")

if __name__ == "__main__":
    set_webhook()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
