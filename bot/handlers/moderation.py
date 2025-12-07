from aiogram import Router, F
from aiogram.types import Message
from ..utils.db import mysql
from ..utils.settings import settings
import aiohttp
import json
import aiomysql
import logging

router = Router()
log = logging.getLogger(__name__)

async def get_chat_settings(chat_id: int):
    """Загружает настройки чата в виде словаря."""
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT settings FROM chat_settings_json WHERE chat_id=%s",
                (chat_id,)
            )
            row = await cur.fetchone()

    if row and "settings" in row and row["settings"]:
        raw = row["settings"]
        try:
            return json.loads(raw) if isinstance(raw, str) else raw
        except Exception as e:
            log.warning(f"Ошибка при парсинге JSON для чата {chat_id}: {e}")
    return {}

@router.message(F.chat.type.in_({"group", "supergroup"}))
async def moderate_message(msg: Message):
    """Автоматическая модерация сообщений в группах."""
    if not msg.text:
        return

    s = await get_chat_settings(msg.chat.id)
    mod = s.get("moderation", {})
    if not mod:
        return

    # 🧩 Универсальная нормализация настроек
    use = {}
    for k, v in mod.items():
        if isinstance(v, dict):
            use[k] = v.get("enabled", False)
        else:
            # если старый формат, просто true/false
            use[k] = bool(v)

    payload = {
        "chat_id": msg.chat.id,
        "text": msg.text,
        "use": use
    }

    async with aiohttp.ClientSession() as sess:
        try:
            async with sess.post(settings.INFER_URL, json=payload) as r:
                data = await r.json()
        except Exception as e:
            log.warning(f"Ошибка при запросе к INFER_URL: {e}")
            return

    # 🧠 Обработка результата
    for category, prob in data.items():
        conf = mod.get(category, {})
        enabled = conf.get("enabled", v if isinstance(conf, bool) else False)
        if enabled and prob >= conf.get("threshold", 0.75):
            action = conf.get("action", "warn")
            await msg.reply(f"⚠️ Обнаружено {category} ({prob:.2f}), действие: {action}")
            # TODO: вызвать helper для mute/ban/warn/log
            break
