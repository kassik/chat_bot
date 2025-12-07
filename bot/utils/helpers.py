import json
import pymysql
from datetime import datetime, timedelta
from aiogram import Bot
from aiogram.types import ChatPermissions

from .db import mysql

async def restrict_user(bot: Bot, chat_id: int, user_id: int, seconds: int):
    perms = ChatPermissions(can_send_messages=False)
    until = datetime.now() + timedelta(seconds=seconds)
    await bot.restrict_chat_member(chat_id, user_id, permissions=perms, until_date=until)

async def log_punishment(chat_id, user_id, moderator_id, kind, reason, duration=None):
    async with mysql() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO punishments(chat_id,user_id,moderator_id,kind,reason,duration_sec)
                       VALUES(%s,%s,%s,%s,%s,%s)""",
                    (chat_id,user_id,moderator_id,kind,reason,duration))
