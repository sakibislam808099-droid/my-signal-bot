import time
import requests
import random
import threading
import telebot
from telebot import types

API_URL = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json"
BOT_TOKEN = "8873896002:AAFKwRHuK2xjyplxGZgWbEn_2XXeCVmEipE"
OWNER_ID = 8458085044
REG_LINK = "https://dkwin9.com/#/register?invitationCode=55761163536"

bot = telebot.TeleBot(BOT_TOKEN)
subscribed_groups = set()
is_signal_enabled = False
history_list = [] 
# স্ট্যাটিস্টিকস রাখার জন্য
total_signals = 0
total_wins = 0
total_losses = 0

def get_color_and_size(number):
    try:
        num = int(number)
        size = "BIG" if num >= 5 else "SMALL"
        if num in [1, 3, 7, 9]: color = "GREEN 💚"
        elif num in [2, 4, 6, 8]: color = "RED ❤️"
        elif num == 0: color = "RED ❤️ + VIOLET 💜"
        elif num == 5: color = "GREEN 💚 + VIOLET 💜"
        else: color = "UNKNOWN ❓"
        return size, color
    except: return "UNKNOWN", "UNKNOWN"

def broadcast(text, markup=None):
    for chat_id in list(subscribed_groups):
        try: bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)
        except: pass

def send_summary():
    summary = f"""╭━━━━━━━━━━━━━━━╮
      📊 DAILY SUMMARY
╰━━━━━━━━━━━━━━━╯

✅ Total Signals : {total_signals}
✅ Total Wins    : {total_wins}
❌ Total Losses  : {total_losses}

━━━━━━━━━━━━━━━━━━
★ THANK YOU FOR TRADING ★
━━━━━━━━━━━━━━━━━━"""
    broadcast(summary)

@bot.message_handler(commands=['start'])
def start_msg(msg):
    if msg.from_user.id != OWNER_ID: return
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("✅ সিগন্যাল অন", "❌ সিগন্যাল অফ", "📋 গ্রুপের তালিকা", "➖ গ্রুপ রিমুভ")
    bot.send_message(msg.chat.id, "✅ কন্ট্রোল প্যানেল চালু হয়েছে।", reply_markup=markup)

@bot.message_handler(commands=['subscribe'])
def sub_group(msg):
    if msg.from_user.id != OWNER_ID: return
    args = msg.text.split()
    if len(args) > 1:
        subscribed_groups.add(args[1])
        bot.reply_to(msg, f"✅ গ্রুপ {args[1]} যুক্ত হয়েছে।")

@bot.message_handler(commands=['remove'])
def rem_group(msg):
    if msg.from_user.id != OWNER_ID: return
    args = msg.text.split()
    if len(args) > 1:
        if args[1] in subscribed_groups:
            subscribed_groups.remove(args[1])
            bot.reply_to(msg, f"✅ {args[1]} রিমুভ হয়েছে।")
        else: bot.reply_to(msg, "❌ আইডিটি লিস্টে নেই।")

@bot.message_handler(func=lambda m: True)
def handle(m):
    global is_signal_enabled, total_signals, total_wins, total_losses
    if m.from_user.id != OWNER_ID: return
    if m.text == "✅ সিগন্যাল অন":
        is_signal_enabled = True
        bot.reply_to(m, "🟢 সিগন্যাল সিস্টেম ON")
    elif m.text == "❌ সিগন্যাল অফ":
        is_signal_enabled = False
        send_summary() # সিগন্যাল অফ করলে রিপোর্ট পাঠাবে
        # রিপোর্ট শেষে কাউন্টার রিসেট করতে চাইলে নিচের ৩ লাইন আনকমেন্ট করুন
        # total_signals = 0
        # total_wins = 0
        # total_losses = 0
        bot.reply_to(m, "🔴 সিগন্যাল সিস্টেম OFF এবং রিপোর্ট পাঠানো হয়েছে।")
    elif m.text == "📋 গ্রুপের তালিকা":
        bot.reply_to(m, str(subscribed_groups) if subscribed_groups else "খালি")
    elif m.text == "➖ গ্রুপ রিমুভ":
        bot.reply_to(m, "গ্রুপ রিমুভ করতে লিখুন: `/remove -100xxxxxxx`")

def get_smart_prediction():
    if len(history_list) < 20: return random.choice(["BIG", "SMALL"])
    big_count = sum(1 for x in history_list if x == "BIG")
    return "SMALL" if big_count > (len(history_list) / 2) else "BIG"

def game_loop():
    global is_signal_enabled, history_list, total_signals, total_wins, total_losses
    last_processed = None
    last_prediction = None
    
    while True:
        if is_signal_enabled and subscribed_groups:
            try:
                data = requests.get(API_URL, timeout=10).json()
                issue = data['data']['list'][0]
                period = int(issue['issueNumber'])
                num = int(issue['number'])
                size, col = get_color_and_size(num)

                if last_processed != period:
                    history_list.append(size)
                    if len(history_list) > 100: history_list = history_list[-100:]

                if last_prediction and last_prediction['period'] == period:
                    win = (last_prediction['size'] == size)
                    if win: total_wins += 1
                    else: total_losses += 1
                    
                    status = "WIN" if win else "LOSS"
                    icon = "✅" if win else "❌"
                    res_text = f"╭━━━━━━━━━━━━━━━╮\n      📊 RESULT REPORT\n╰━━━━━━━━━━━━━━━╯\n\n{icon} Status   : {status}\n\n◈ Period : {period}\n\n➤ Result : {num} ({size})\n\n━━━━━━━━━━━━━━━━━━\n★ {'STAY AHEAD • KEEP WINNING' if win else 'BETTER LUCK NEXT ROUND'} ★\n━━━━━━━━━━━━━━━━━━"
                    broadcast(res_text)
                    last_prediction = None
                
                if last_processed != period:
                    next_p = period + 1
                    pred_size = get_smart_prediction()
                    num_sig = random.choice([5,6,7,8,9]) if pred_size == "BIG" else random.choice([0,1,2,3,4])
                    _, pred_col = get_color_and_size(num_sig)
                    
                    total_signals += 1
                    sig_text = f"╭━━━━━━━━━━━━━━━╮\n     🎰 DKWIN 1M SIGNAL\n╰━━━━━━━━━━━━━━━╯\n\n◈ Period : {next_p}\n\n➤ Size    : {pred_size}\n➤ Color   : {pred_col}\n➤ Number  : {num_sig}\n\n━━━━━━━━━━━━━━━━━━\n★ TRADE WISE • STAY SAFE ★\n━━━━━━━━━━━━━━━━━━"
                    markup = types.InlineKeyboardMarkup()
                    markup.add(types.InlineKeyboardButton("🔗 Register", url=REG_LINK))
                    broadcast(sig_text, markup)
                    
                    last_prediction = {'period': next_p, 'size': pred_size}
                    last_processed = period
            except: pass
        time.sleep(5)

threading.Thread(target=game_loop, daemon=True).start()
bot.infinity_polling()
