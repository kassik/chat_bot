import asyncio
import logging
from datetime import datetime
from aiogram import Router, Bot, F
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest
from ..utils.db import mysql
from ..utils.ranks import get_rang_settings, build_rank_title, safe_title
import aiomysql

router = Router()
log = logging.getLogger(__name__)

# -----------------------
# 🧠 Обновление репутации
# -----------------------
async def update_rep(bot: Bot, chat_id: int, user_id: int, delta: int):
    """
    Обновляет репутацию пользователя и, при необходимости, выдает ранг.
    """
    now = datetime.utcnow()
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("""
                INSERT INTO user_reputation (chat_id, user_id, reputation, last_change)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    reputation = reputation + VALUES(reputation),
                    last_change = VALUES(last_change)
            """, (chat_id, user_id, delta, now))
            await conn.commit()

            # Получаем новое количество очков
            await cur.execute("SELECT reputation FROM user_reputation WHERE chat_id=%s AND user_id=%s",
                              (chat_id, user_id))
            row = await cur.fetchone()
            points = row["reputation"] if row else 0

    # Получаем настройки рангов из JSON
    rang_conf = await get_rang_settings(chat_id)
    if not rang_conf.get("enabled", True):
        return

    title = build_rank_title(points, rang_conf["thresholds"])  # ♝ Новичок и т.д.
    log.info(f"🎖 {user_id} → {title} ({points} очков)")

    # Пытаемся выдать кастомный титул
    try:
        member_status = await bot.get_chat_member(chat_id, user_id)

        # если пользователь не админ — повышаем с минимальными правами
        if member_status.status not in ("administrator", "creator"):
            await bot.promote_chat_member(
                chat_id=chat_id,
                user_id=user_id,
                can_manage_chat=False,
                can_post_messages=False,
                can_edit_messages=False,
                can_delete_messages=False,
                can_manage_video_chats=False,
                can_restrict_members=False,
                can_promote_members=False,
                can_change_info=False,
                can_invite_users=True,  # минимальное право, иначе нельзя поставить титул
                can_pin_messages=False,
            )
            log.info(f"🔹 Пользователь {user_id} повышен до администратора (для ранга)")

        # добавляем очки прямо в тайтл
        custom_title = f"{safe_title(title)}: {points}"

        # Telegram обрезает >16 символов, поэтому урезаем, чтобы не было ошибки
        if len(custom_title) > 16:
            custom_title = custom_title[:16]

        await bot.set_chat_administrator_custom_title(
            chat_id=chat_id,
            user_id=user_id,
            custom_title=custom_title
        )
        log.info(f"🏅 Титул установлен: {custom_title}")

    except TelegramBadRequest as e:
        if "user is not an administrator" in str(e):
            log.warning(f"⚠️ Пользователь {user_id} не админ — Telegram не разрешил титул.")
        else:
            log.warning(f"⚠️ Ошибка Telegram при выдаче ранга {user_id}: {e}")
    except Exception as e:
        log.exception(f"❌ Ошибка при установке ранга {user_id}: {e}")


# -------------------------
# 1️⃣ Репутация за "спасибо"
# -------------------------
THANK_WORDS = ["спасибо", "спс", "благодарю", "thx", "thanks"]

@router.message()
async def handle_thanks(msg: Message, bot: Bot):
    """Добавляет репутацию, если сообщение содержит 'спасибо' и это ответ"""
    if not msg.text or not msg.reply_to_message:
        return

    text = msg.text.lower()
    if not any(word in text for word in THANK_WORDS):
        return

    target = msg.reply_to_message.from_user
    if not target or target.id == msg.from_user.id or target.is_bot:
        return  # нельзя благодарить себя или бота

    await update_rep(bot, msg.chat.id, target.id, +1)

    # уведомление
    sent = await msg.reply(
        f"💚 {target.mention_html()} получает <b>+1</b> репутации за помощь!",
        parse_mode="HTML",
    )

    await asyncio.sleep(30)
    try:
        await msg.delete()
        await sent.delete()
    except Exception:
        pass


# -------------------------
# 2️⃣ Команды /реп и /реп-
# -------------------------
@router.message(F.text.regexp(r"^/реп(\+)?$"))
async def handle_plus_rep(msg: Message, bot: Bot):
    """Повышение репутации"""
    if not msg.reply_to_message:
        return await msg.reply("⚠️ Используй /реп в ответ на сообщение пользователя.")

    target = msg.reply_to_message.from_user
    if target.id == msg.from_user.id or target.is_bot:
        return await msg.reply("🤖 Себе репутацию добавить нельзя.")

    await update_rep(bot, msg.chat.id, target.id, +1)
    await msg.reply(f"👍 {target.mention_html()} получил <b>+1</b> к репутации!", parse_mode="HTML")


@router.message(F.text.regexp(r"^/реп-$"))
async def handle_minus_rep(msg: Message, bot: Bot):
    """Понижение репутации"""
    if not msg.reply_to_message:
        return await msg.reply("⚠️ Используй /реп- в ответ на сообщение пользователя.")

    target = msg.reply_to_message.from_user
    if target.id == msg.from_user.id or target.is_bot:
        return await msg.reply("🤖 Себе репутацию снижать нельзя.")

    await update_rep(bot, msg.chat.id, target.id, -1)
    await msg.reply(f"👎 {target.mention_html()} получил <b>-1</b> к репутации.", parse_mode="HTML")


# -------------------------
# 💬 /репутация
# -------------------------
@router.message(F.text.regexp(r"^/репутац(ия|ия@.+)?$"))
async def handle_show_rep(msg: Message):
    """Показывает репутацию пользователя (в ответ или свою)"""
    target = msg.reply_to_message.from_user if msg.reply_to_message else msg.from_user
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT reputation FROM user_reputation WHERE chat_id=%s AND user_id=%s",
                              (msg.chat.id, target.id))
            row = await cur.fetchone()
            points = row["reputation"] if row else 0

    rang_conf = await get_rang_settings(msg.chat.id)
    title = build_rank_title(points, rang_conf["thresholds"])

    await msg.reply(f"{title}: <b>{points}</b>", parse_mode="HTML")
