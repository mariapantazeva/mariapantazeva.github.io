#!/usr/bin/env python3
"""Публикация постов из publisher/queue в Telegram-канал.
Ключ бота берётся только из секрета TG_BOT_TOKEN. Повтор исключён двумя проверками:
запись в published.json и поиск заголовка (guard) на публичной странице канала."""
import glob, json, os, sys, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

CHANNEL = -1004375303336
PUBLIC = "https://t.me/s/bazi_pantazeva"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "published.json")
MAX_LATE_HOURS = 12

def now_local():
    return datetime.now(ZoneInfo("Europe/Ljubljana")).replace(tzinfo=None)

def channel_page():
    try:
        req = urllib.request.Request(PUBLIC, headers={"user-agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception as e:
        print("страница канала недоступна:", e)
        return None

def already_on_channel(page, guard):
    if page is None:
        return False
    return guard in page or guard.replace("&", "&amp;") in page

def send(token, post):
    body = json.dumps({
        "chat_id": CHANNEL, "text": post["html"], "parse_mode": "HTML",
        "link_preview_options": {"url": post["cover"], "prefer_large_media": True, "show_above_text": True},
    }).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                 headers={"content-type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        return json.load(e)

def main():
    token = os.environ.get("TG_BOT_TOKEN", "")
    force = os.environ.get("FORCE_ID", "").strip()
    state = json.load(open(STATE, encoding="utf-8"))
    page = channel_page()
    now = now_local()
    changed = False
    for path in sorted(glob.glob(os.path.join(HERE, "queue", "*.json"))):
        post = json.load(open(path, encoding="utf-8"))
        pid = str(post["id"])
        if pid in state["published"]:
            continue
        if already_on_channel(page, post["guard"]):
            print(f"{pid}: уже есть в канале, пропускаю")
            state["published"][pid] = {"note": "found on channel"}
            changed = True
            continue
        due = datetime.fromisoformat(post["at"])
        late = (now - due).total_seconds() / 3600
        if pid != force and not (0 <= late <= MAX_LATE_HOURS):
            print(f"{pid}: ещё не время или просрочен ({post['at']}, сейчас {now:%Y-%m-%dT%H:%M})")
            continue
        if not token:
            print(f"{pid}: ГОТОВ К ПУБЛИКАЦИИ, но нет секрета TG_BOT_TOKEN")
            continue
        j = send(token, post)
        if j.get("ok"):
            mid = j["result"]["message_id"]
            print(f"{pid}: опубликовано, сообщение {mid}")
            state["published"][pid] = {"message_id": mid, "at": now.isoformat(timespec="minutes")}
            changed = True
        else:
            print(f"{pid}: ошибка Телеграма:", j.get("description"))
            sys.exit(1)
    if changed:
        json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

main()
