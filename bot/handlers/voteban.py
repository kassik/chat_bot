import asyncio
import logging
import json
from datetime import datetime, timedelta
from aiogram import Router, Bot, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command

from ..filters.chat_type import IsGroup
from ..utils.defaults import load_default_settings
from ..utils.db import mysql
import aiomysql

router = Router()
DEFAULT_SETTINGS = load_default_settings()

# 🧠 Активные голосования: (chat_id, target_id)
votebans = {}

# Последний запуск пользователем
initiator_last = {}

log = logging.getLogger(__name__)


@router.message(IsGroup(), Command("voteban"))
async def start_voteban(msg: Message, bot: Bot):
    """Создаёт голосование за бан пользователя (в ответ на сообщение)."""
    logging.info("🚀 Команда /voteban получена")

    if not msg.reply_to_message:
        return await msg.reply("⚠️ Используй /voteban в ответ на сообщение нарушителя.")

    chat_id = msg.chat.id
    target = msg.reply_to_message.from_user
    initiator = msg.from_user
    now = datetime.utcnow()

    # Загружаем настройки из базы
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT settings FROM chat_settings_json WHERE chat_id=%s", (chat_id,))
            row = await cur.fetchone()

    if row and row.get("settings"):
        try:
            settings = json.loads(row["settings"]) if isinstance(row["settings"], str) else row["settings"]
        except json.JSONDecodeError:
            settings = DEFAULT_SETTINGS
    else:
        settings = DEFAULT_SETTINGS

    vb = settings.get("voteban", {})

    USER_COOLDOWN = timedelta(minutes=vb.get("user_cooldown", 30))
    TARGET_COOLDOWN = timedelta(minutes=vb.get("target_cooldown", 10))
    VOTE_GOAL = vb.get("vote_goal", 10)
    VOTE_TIMEOUT = timedelta(minutes=vb.get("vote_timeout", 15))

    # нельзя банить ботов
    if target.is_bot:
        return await msg.reply("🤖 Нельзя банить ботов.")

    # если уже есть активное голосование в этом чате
    for (c_id, _), data in votebans.items():
        if c_id == chat_id and datetime.utcnow() - data["created"] < VOTE_TIMEOUT:
            return await msg.reply("⚠️ В этом чате уже идёт голосование. Дождись его окончания.")

    # кулдаун инициатора
    if initiator.id in initiator_last and now - initiator_last[initiator.id] < USER_COOLDOWN:
        remain = int((USER_COOLDOWN - (now - initiator_last[initiator.id])).total_seconds() // 60)
        return await msg.reply(f"⌛ Ты уже запускал голосование недавно. Попробуй через {remain} мин.")

    # кулдаун цели
    key = (chat_id, target.id)
    if key in votebans and now - votebans[key]["created"] < TARGET_COOLDOWN:
        remain = int((TARGET_COOLDOWN - (now - votebans[key]['created'])).total_seconds() // 60)
        return await msg.reply(f"⚠️ Против {target.full_name} уже было голосование недавно. Подожди {remain} мин.")

    # кнопки
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=f"⚒️ Наказать (0/{VOTE_GOAL})", callback_data=f"voteban_for:{chat_id}:{target.id}"),
        InlineKeyboardButton(text=f"💬 Помиловать (0/{VOTE_GOAL})", callback_data=f"voteban_against:{chat_id}:{target.id}")
    ]])

    text = (
        f"🗳 <b>Голосование за бан</b>\n\n"
        f"Нарушитель: <b>{target.full_name}</b>\n"
        f"Инициатор: {initiator.mention_html()}\n\n"
        f"Первый до {VOTE_GOAL} голосов решает судьбу!\n"
        f"⏰ Голосование закроется через {VOTE_TIMEOUT.seconds // 60} минут."
    )

    poll_msg = await msg.answer(text, reply_markup=kb)
    votebans[key] = {
        "initiator": initiator.id,
        "message_id": poll_msg.message_id,
        "created": now,
        "votes_for": set(),
        "votes_against": set(),
        "chat_id": chat_id,
        "target_id": target.id,
        "timeout": VOTE_TIMEOUT.total_seconds(),
        "goal": VOTE_GOAL,
    }
    initiator_last[initiator.id] = now

    log.info(f"🗳 Голосование начато в {chat_id}: против {target.full_name} (инициатор {initiator.full_name})")

    asyncio.create_task(auto_close_voteban(bot, chat_id, target.id))


async def auto_close_voteban(bot: Bot, chat_id: int, target_id: int):
    key = (chat_id, target_id)
    vote = votebans.get(key)
    if not vote:
        return
    await asyncio.sleep(vote["timeout"])
    vote = votebans.pop(key, None)
    if not vote:
        return
    try:
        await bot.edit_message_text(
            chat_id=chat_id,
            message_id=vote["message_id"],
            text="⏰ Время вышло! Голосование закрыто без результата."
        )
    except Exception:
        pass
    log.info(f"⏰ Голосование в чате {chat_id} закрыто по таймеру.")



@router.callback_query(F.data.startswith("voteban_"))
async def handle_vote(callback: CallbackQuery, bot: Bot):
    try:
        action, chat_id, target_id = callback.data.split(":")
        chat_id = int(chat_id)
        target_id = int(target_id)
        user_id = callback.from_user.id
        key = (chat_id, target_id)

        vote = votebans.get(key)
        if not vote:
            return await callback.answer("⏳ Голосование уже завершено.", show_alert=True)

        VOTE_GOAL = vote["goal"]  # <── используем значение из активного голосования

        # нельзя голосовать дважды
        if user_id in vote["votes_for"] or user_id in vote["votes_against"]:
            return await callback.answer("❗ Ты уже голосовал.", show_alert=True)

        if action == "voteban_for":
            vote["votes_for"].add(user_id)
        else:
            vote["votes_against"].add(user_id)

        votes_for = len(vote["votes_for"])
        votes_against = len(vote["votes_against"])

        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text=f"⚒️ Наказать ({votes_for}/{VOTE_GOAL})",
                callback_data=f"voteban_for:{chat_id}:{target_id}"
            ),
            InlineKeyboardButton(
                text=f"💬 Помиловать ({votes_against}/{VOTE_GOAL})",
                callback_data=f"voteban_against:{chat_id}:{target_id}"
            )
        ]])

        await callback.message.edit_reply_markup(reply_markup=kb)
        await callback.answer("✅ Голос засчитан!")

        # результат
        if votes_for >= VOTE_GOAL:
            try:
                await bot.ban_chat_member(chat_id, target_id)
                await callback.message.edit_text(
                    f"✅ <b>Пользователь забанен!</b>\n\n" 
                    f"Решением {votes_for}/{VOTE_GOAL} голосов 'Наказать'."
                )
                log.info(f"🚫 Пользователь {target_id} забанен по итогам голосования.")
            except Exception as e:
                await callback.message.edit_text(f"⚠️ Не удалось забанить пользователя: {e}")
                log.warning(f"Ошибка при бане {target_id}: {e}")
            votebans.pop(key, None)

        elif votes_against >= VOTE_GOAL:
            await callback.message.edit_text(
                f"🙏 Пользователь помилован большинством голосов ({votes_against}/{VOTE_GOAL})."
            )
            log.info(f"🙏 Пользователь {target_id} помилован.")
            votebans.pop(key, None)

    except Exception as e:
        log.exception(f"Ошибка при обработке голосования: {e}")
        await callback.answer("⚠️ Произошла ошибка.")