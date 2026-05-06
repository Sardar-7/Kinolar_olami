import telebot
import json
import os
import time
from telebot import types

# --- SOZLAMALAR ---
TOKEN = "8689012534:AAEx5llXFT1V16a2S9-r4nv50AP3AY3ZG3U"
ADMIN_ID = 7583995980 
CHANNELS = ["@kanal_yuzeri"] # Majburiy obuna kanallari (masalan: @uz_kino)

bot = telebot.TeleBot(TOKEN)
DATABASE_FILE = "kino_bazasi.json"
USERS_FILE = "users.json"

# Fayllarni tekshirish
for file in [DATABASE_FILE, USERS_FILE]:
    if not os.path.exists(file):
        with open(file, 'w') as f: json.dump({}, f)

def load_json(file):
    with open(file, 'r') as f: return json.load(f)

def save_json(file, data):
    with open(file, 'w') as f: json.dump(data, f, indent=4, ensure_ascii=False)

# --- MAJBURIY OBUNA TEKSHIRISH ---
def check_sub(user_id):
    for channel in CHANNELS:
        try:
            status = bot.get_chat_member(channel, user_id).status
            if status == 'left': return False
        except: return True # Agar bot kanalda admin bo'lmasa tekshira olmaydi
    return True

# --- ASOSIY MENYU ---
def main_menu(is_admin=False):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🔍 Kino qidirish", "📊 Statistika")
    if is_admin:
        markup.add("➕ Kino qo'shish", "📢 Reklama yuborish")
    return markup

@bot.message_handler(commands=['start'])
def start(m):
    users = load_json(USERS_FILE)
    users[str(m.chat.id)] = m.from_user.first_name
    save_json(USERS_FILE, users)
    
    if not check_sub(m.chat.id):
        markup = types.InlineKeyboardMarkup()
        for ch in CHANNELS:
            markup.add(types.InlineKeyboardButton("Obuna bo'lish ➕", url=f"https://t.me/{ch[1:]}"))
        markup.add(types.InlineKeyboardButton("Tekshirish ✅", callback_data="check"))
        bot.send_message(m.chat.id, "❌ Boshlash uchun kanalimizga a'zo bo'ling!", reply_markup=markup)
        return

    is_admin = (m.from_user.id == ADMIN_ID)
    bot.send_message(m.chat.id, f"👋 Salom, {m.from_user.first_name}!", reply_markup=main_menu(is_admin))

@bot.callback_query_handler(func=lambda call: call.data == "check")
def check_callback(call):
    if check_sub(call.message.chat.id):
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, "✅ Rahmat! Endi botdan foydalanishingiz mumkin.", reply_markup=main_menu(call.from_user.id == ADMIN_ID))
    else:
        bot.answer_callback_query(call.id, "❌ Hali obuna bo'lmadingiz!", show_alert=True)

# --- ADMIN FUNKSIYALARI ---

@bot.message_handler(func=lambda m: m.text == "📊 Statistika")
def stats(m):
    users = load_json(USERS_FILE)
    kinolar = load_json(DATABASE_FILE)
    text = f"📊 **Bot statistikasi:**\n\n👤 Foydalanuvchilar: {len(users)}\n🎬 Kinolar soni: {len(kinolar)}"
    bot.send_message(m.chat.id, text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.text == "➕ Kino qo'shish" and m.from_user.id == ADMIN_ID)
def add_kino(m):
    msg = bot.send_message(m.chat.id, "🔢 Kino uchun **kod** kiriting:", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, get_kod)

def get_kod(m):
    kod = m.text
    msg = bot.send_message(m.chat.id, "📝 Kino **nomini** kiriting:")
    bot.register_next_step_handler(msg, lambda msg: get_nom(msg, kod))

def get_nom(m, kod):
    nom = m.text
    msg = bot.send_message(m.chat.id, "📥 Kino **videosini** yuboring:")
    bot.register_next_step_handler(msg, lambda msg: save_kino(msg, kod, nom))

def save_kino(m, kod, nom):
    if m.content_type == 'video':
        data = load_json(DATABASE_FILE)
        data[kod] = {"file_id": m.video.file_id, "nomi": nom}
        save_json(DATABASE_FILE, data)
        bot.send_message(m.chat.id, "✅ Kino bazaga qo'shildi!", reply_markup=main_menu(True))
    else:
        bot.send_message(m.chat.id, "❌ Xato! Video yuboring.", reply_markup=main_menu(True))

@bot.message_handler(func=lambda m: m.text == "📢 Reklama yuborish" and m.from_user.id == ADMIN_ID)
def ads(m):
    msg = bot.send_message(m.chat.id, "📝 Reklama matnini (yoki rasm/video) yuboring:")
    bot.register_next_step_handler(msg, send_ads)

def send_ads(m):
    users = load_json(USERS_FILE)
    count = 0
    for user_id in users:
        try:
            bot.copy_message(user_id, m.chat.id, m.message_id)
            count += 1
        except: pass
    bot.send_message(m.chat.id, f"✅ Reklama {count} ta foydalanuvchiga yuborildi.")

# --- KINO QIDIRISH ---
@bot.message_handler(func=lambda m: True)
def find(m):
    if not check_sub(m.chat.id): return
    data = load_json(DATABASE_FILE)
    if m.text in data:
        k = data[m.text]
        bot.send_video(m.chat.id, k['file_id'], caption=f"🎬 {k['nomi']}\n\n✨ @Kinolar_olami_bot")
    elif m.text == "🔍 Kino qidirish":
        bot.send_message(m.chat.id, "🔢 Kino kodini yuboring:")
    else:
        bot.send_message(m.chat.id, "😔 Kino topilmadi.")

bot.infinity_polling()
