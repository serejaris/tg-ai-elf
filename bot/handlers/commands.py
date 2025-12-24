from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot.services.history import history_service

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer("Привет! Отправь мне сообщение, и я отвечу с помощью AI.")


@router.message(Command("clear"))
async def cmd_clear(message: Message) -> None:
    history_service.clear(message.chat.id)
    await message.answer("История очищена.")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "/start - Начать диалог\n"
        "/clear - Очистить историю\n"
        "/help - Справка"
    )
