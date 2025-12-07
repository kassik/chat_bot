import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode

from .utils.settings import settings
from .handlers import base, moderation, voteban, reputation

logging.basicConfig(level=logging.INFO)

async def main():
    bot = Bot(token=settings.BOT_TOKEN, session=AiohttpSession(), default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_routers(base.router, voteban.router,reputation.router, moderation.router)

    # 🚀 Важно! aiogram 3 не получает special updates, пока их явно не разрешишь:
    await dp.start_polling(
        bot,
        allowed_updates=dp.resolve_used_update_types(),  # автоматически собирает все типы
    )

if __name__ == "__main__":
    asyncio.run(main())
