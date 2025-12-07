import json

from aiogram import Router, Bot
from aiogram.filters import Command
from aiogram.enums import ChatMemberStatus
from aiogram.types import (
    Message,
    ChatMemberUpdated,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from ..utils.defaults import load_default_settings
from ..filters.chat_type import IsPrivate, IsGroup
from ..utils.settings import settings
from ..utils.db import mysql
import aiomysql
import logging

router = Router()
DEFAULT_SETTINGS = load_default_settings()

@router.message(IsPrivate(), Command("start"))
async def cmd_start(message: Message):
    """
    Отправляет инструкцию по добавлению бота в чат с кнопкой приглашения.
    """
    bot_username = (await message.bot.get_me()).username
    add_link = f"https://t.me/{bot_username}?startgroup=true&admin=delete_messages+ban_users+invite_users"

    text = (
        "👋 Привет!\n\n"
        "Я — AI модератор чатов.\n\n"
        "Чтобы я начал работу:\n"
        "1️⃣ Добавь меня в свой чат.\n"
        "2️⃣ Дай мне права администратора (они уже будут отмечены автоматически).\n"
        "3️⃣ После добавления я пришлю сообщение о готовности.\n\n"
        "👇 Нажми кнопку ниже, чтобы добавить бота:"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить бота в группу", url=add_link)]
    ])

    await message.answer(text, reply_markup=kb)


@router.my_chat_member()
async def handle_my_chat_member(update: ChatMemberUpdated, bot: Bot):
    me = await bot.get_me()
    if update.new_chat_member.user.id != me.id:
        return  # не наш бот

    chat = update.chat
    user = update.from_user
    owner_id = user.id  # тот, кто добавил
    chat_type = getattr(chat.type, "value", chat.type)

    logging.info(f"📥 Бота добавил {user.full_name} в {chat.title}")

    # ✅ Бота добавили или вернули
    if update.new_chat_member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER):
        async with mysql() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    INSERT INTO chats (id, type, title, owner_id, is_active)
                    VALUES (%s, %s, %s, %s, TRUE) AS new
                    ON DUPLICATE KEY UPDATE
                        chats.title = new.title,
                        chats.owner_id = new.owner_id,
                        chats.is_active = TRUE
                    """,
                    (chat.id, chat_type, chat.title, owner_id),
                )

                await cur.execute("""
                  INSERT INTO chat_settings_json (chat_id, settings)
                  VALUES (%s, %s) ON DUPLICATE KEY
                  UPDATE settings = settings
                  """, (chat.id, json.dumps(DEFAULT_SETTINGS))
                )


        # ⚙️ Уведомление пользователю
        if not user.is_bot:
            try:
                kb = InlineKeyboardMarkup(inline_keyboard=[[
                    InlineKeyboardButton(
                        text="⚙️ Открыть панель управления",
                        web_app=dict(url=f"{settings.WEBAPP_URL}?chat_id={chat.id}")
                    )
                ]])
                await bot.send_message(
                    user.id,
                    f"✅ Бот успешно добавлен в чат <b>{chat.title}</b>.\n"
                    f"Вы теперь можете управлять его настройками:",
                    reply_markup=kb,
                )
                logging.info(f"📩 Панель отправлена {user.id} ({user.full_name})")
            except Exception as e:
                logging.warning(f"⚠️ Не удалось отправить сообщение {user.id}: {e}")

    # 🚫 Бота удалили
    elif update.new_chat_member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
        async with mysql() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "UPDATE chats SET is_active=FALSE WHERE id=%s",
                    (chat.id,)
                )
        logging.info(f"❌ Бот удалён из чата {chat.title} ({chat.id})")

