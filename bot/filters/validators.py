from aiogram.filters import Filter
from aiogram.types import Message

from config import settings


class MessageLengthFilter(Filter):
    async def __call__(self, message: Message) -> bool:
        if not message.text:
            return False

        if len(message.text) > settings.max_message_length:
            await message.answer(
                f"⚠️ Сообщение слишком длинное (макс. {settings.max_message_length} символов)"
            )
            return False

        return True
