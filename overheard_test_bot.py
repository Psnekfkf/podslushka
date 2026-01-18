import os
import requests
import time
from datetime import datetime

# ===== Токен из Env =====
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise ValueError("TOKEN не найден! Добавь переменную окружения TOKEN в Env.")

# ===== ID каналов =====
MAIN_CHANNEL_ID = -1003623180236  # основной канал
LOG_CHANNEL_ID  = -1003535405887  # лог канал

API_URL = f"https://api.telegram.org/bot{TOKEN}"
BAN_FILE = "banned_users.txt"

# ===== Функции =====
def now():
    dt = datetime.now()
    return dt.strftime("%d.%m.%Y"), dt.strftime("%H:%M:%S")

def is_banned(user_id: int) -> bool:
    if not os.path.exists(BAN_FILE):
        return False
    with open(BAN_FILE, "r") as f:
        return str(user_id) in f.read().splitlines()

def send_message(chat_id, text):
    resp = requests.post(f"{API_URL}/sendMessage", data={"chat_id": chat_id, "text": text})
    if resp.status_code != 200:
        print(f"Ошибка отправки в {chat_id}: {resp.text}")
    return resp

def send_file(chat_id, file_id, type_, caption=None):
    url_map = {
        "photo": f"{API_URL}/sendPhoto",
        "video": f"{API_URL}/sendVideo",
        "voice": f"{API_URL}/sendVoice",
        "video_note": f"{API_URL}/sendVideoNote",
    }
    url = url_map.get(type_)
    if not url:
        return
    data = {"chat_id": chat_id}
    if caption:
        data["caption"] = caption
    key = "photo" if type_ == "photo" else type_
    data[key] = file_id
    resp = requests.post(url, data=data)
    if resp.status_code != 200:
        print(f"Ошибка отправки {type_} в {chat_id}: {resp.text}")

# ===== Сброс offset для новых сообщений =====
offset = 0
print("Бот запущен ✅")

# ===== Основной цикл =====
while True:
    try:
        updates = requests.get(f"{API_URL}/getUpdates", params={"timeout": 30, "offset": offset}).json()
        for update in updates.get("result", []):
            offset = update["update_id"] + 1

            if "message" not in update:
                continue

            msg = update["message"]
            if msg["chat"]["type"] != "private":
                continue

            user = msg["from"]
            user_id = user["id"]
            username = user.get("username", "нет")
            chat_id = msg["chat"]["id"]

            # Проверка бана
            if is_banned(user_id):
                send_message(chat_id, "🚫 Ты заблокирован.")
                continue

            text = msg.get("text")
            date, clock = now()
            base_log = (
                f"🚨 НОВОЕ СООБЩЕНИЕ\n\n"
                f"👤 ID: {user_id}\n"
                f"🔗 @{username}\n"
                f"📅 {date}\n"
                f"⏰ {clock}\n"
            )

            # ===== Обработка текста =====
            if text:
                if text == "/start":
                    send_message(chat_id, "Напиши сообщение — оно анонимно появится в канале 👀")
                    continue
                send_message(MAIN_CHANNEL_ID, f"📢 Анонимно\n\n{text}\n\n🕒 {date} | {clock}")
                send_message(LOG_CHANNEL_ID, base_log + f"📦 Тип: текст\n\n💬 {text}")

            # ===== Голос =====
            elif "voice" in msg:
                fid = msg["voice"]["file_id"]
                send_file(MAIN_CHANNEL_ID, fid, "voice", f"📢 Анонимно\n\n🕒 {date} | {clock}")
                send_file(LOG_CHANNEL_ID, fid, "voice", base_log + "📦 Тип: голосовое")

            # ===== Фото =====
            elif "photo" in msg:
                fid = msg["photo"][-1]["file_id"]
                send_file(MAIN_CHANNEL_ID, fid, "photo", f"📢 Анонимно\n\n🕒 {date} | {clock}")
                send_file(LOG_CHANNEL_ID, fid, "photo", base_log + "📦 Тип: фото")

            # ===== Видео =====
            elif "video" in msg:
                fid = msg["video"]["file_id"]
                send_file(MAIN_CHANNEL_ID, fid, "video", f"📢 Анонимно\n\n🕒 {date} | {clock}")
                send_file(LOG_CHANNEL_ID, fid, "video", base_log + "📦 Тип: видео")

            # ===== Видео-кружок =====
            elif "video_note" in msg:
                fid = msg["video_note"]["file_id"]
                send_file(MAIN_CHANNEL_ID, fid, "video_note")
                send_file(LOG_CHANNEL_ID, fid, "video_note")
                send_message(LOG_CHANNEL_ID, base_log + "📦 Тип: видеокружок")

            else:
                send_message(chat_id, "Этот тип сообщения пока не поддерживается.")
                continue

            # Подтверждение отправки
            send_message(chat_id, "Сообщение отправлено ✅")

    except Exception as e:
        print("Ошибка:", e)
        time.sleep(5)
