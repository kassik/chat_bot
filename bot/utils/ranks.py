import json
import logging
import aiomysql
from ..utils.db import mysql

log = logging.getLogger(__name__)

# Названия рангов по умолчанию (редактируются в веб-панели)
DEFAULT_RANK_LABELS = {
    0: "Новичок",
    100: "Бывает",
    200: "Эксперт",
}

async def ensure_rang_system(chat_id: int):
    """Гарантирует наличие секции rang_system в JSON с дефолтными порогами и enabled."""
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT settings FROM chat_settings_json WHERE chat_id=%s", (chat_id,))
            row = await cur.fetchone()
            if not row:
                return
            settings = json.loads(row["settings"])
            rs = settings.setdefault("rang_system", {})
            rs.setdefault("enabled", True)
            rs.setdefault("thresholds", DEFAULT_RANK_LABELS)  # только ЛЕЙБЛЫ
            await cur.execute(
                "UPDATE chat_settings_json SET settings=%s WHERE chat_id=%s",
                (json.dumps(settings, ensure_ascii=False), chat_id),
            )
            await conn.commit()

async def get_rang_settings(chat_id: int) -> dict:
    """Возвращает конфиг rang_system из JSON. Если нет — дефолт."""
    async with mysql() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT settings FROM chat_settings_json WHERE chat_id=%s", (chat_id,))
            row = await cur.fetchone()
            if not row:
                return {"enabled": True, "thresholds": DEFAULT_RANK_LABELS}
            settings = json.loads(row["settings"])
            rs = settings.get("rang_system", {"enabled": True, "thresholds": DEFAULT_RANK_LABELS})
            # приведение ключей-порогов к int
            rs["thresholds"] = {int(k): v for k, v in rs.get("thresholds", DEFAULT_RANK_LABELS).items()}
            return rs

# ── ЭМОДЗИ ранга (фиксированная логика, как просил)
def rank_symbol(points: int) -> str:
    if points > 200:
        return "♛"
    elif points > 100:
        return "♜"
    else:
        return "♝"

# ── Подбор НАЗВАНИЯ ранга из JSON-порогов (максимальный порог <= points)
def rank_label(points: int, thresholds: dict[int, str]) -> str:
    label = None
    for thr in sorted(thresholds.keys()):
        if points >= thr:
            label = thresholds[thr]
        else:
            break
    return label or DEFAULT_RANK_LABELS[0]

# ── Итоговый титул для Telegram: "эмодзи + пробел + лейбл"
def build_rank_title(points: int, thresholds: dict[int, str]) -> str:
    return f"{rank_symbol(points)} {rank_label(points, thresholds)}"

# (опционально) трим до лимита Telegram (кастомный тайтл ≤ 16 символов)
def safe_title(title: str, limit: int = 16) -> str:
    return title if len(title) <= limit else title[:limit]
