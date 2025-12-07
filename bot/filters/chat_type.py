from aiogram.filters import BaseFilter
from aiogram.types import Message

class IsPrivate(BaseFilter):
    """Фильтр: сообщение из личного чата"""
    async def __call__(self, message: Message) -> bool:
        return message.chat.type == "private"

class IsGroup(BaseFilter):
    """Фильтр: сообщение из группы или супергруппы"""
    async def __call__(self, message: Message) -> bool:
        return message.chat.type in ("group", "supergroup")
