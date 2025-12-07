from fastapi import APIRouter, HTTPException
from ..utils.db import mysql
from bot.models.settings_model import ChatSettings
import json

router = APIRouter(prefix="/settings", tags=["settings"])

@router.get("/{chat_id}")
async def get_settings(chat_id:int):
    async with mysql() as conn, conn.cursor() as cur:
        cur.execute("SELECT settings FROM chat_settings WHERE chat_id=%s", (chat_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(404, "Chat not found")
    return json.loads(row["settings"])

@router.put("/{chat_id}")
async def update_settings(chat_id:int, payload: ChatSettings):
    async with mysql() as conn, conn.cursor() as cur:
        cur.execute("UPDATE chat_settings SET settings=%s WHERE chat_id=%s",
                    (json.dumps(payload.dict(), ensure_ascii=False), chat_id))
        conn.commit()
    return {"ok": True}
