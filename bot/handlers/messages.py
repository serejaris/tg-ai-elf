import logging

from aiogram import Router
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender

from bot.services.llm import llm_service
from bot.services.history import history_service
from bot.filters.validators import MessageLengthFilter

logger = logging.getLogger(__name__)
router = Router()


@router.message(MessageLengthFilter())
async def handle_message(message: Message) -> None:
    if not message.text:
        return

    chat_id = message.chat.id
    history_service.add_message(chat_id, "user", message.text)

    async with ChatActionSender.typing(bot=message.bot, chat_id=chat_id):
        try:
            response = await llm_service.complete(history_service.get_messages(chat_id))
            history_service.add_message(chat_id, "assistant", response)
            await message.answer(response)
        except Exception as e:
            logger.error(f"LLM error: {e}")
            history_service.remove_last(chat_id)
            await message.answer("⚠️ Ошибка AI, попробуй позже")
