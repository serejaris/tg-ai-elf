import asyncio
import logging
import sys
from os import getenv

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

TOKEN = getenv("TELEGRAM_BOT_TOKEN")
OPENROUTER_API_KEY = getenv("OPENROUTER_API_KEY")
MODEL = getenv("MODEL", "anthropic/claude-sonnet-4-20250514")
SYSTEM_PROMPT = getenv("SYSTEM_PROMPT", "Ты дружелюбный помощник. Отвечай кратко и по делу.")

dp = Dispatcher()


async def call_openrouter(user_message: str) -> str:
    """Send message to OpenRouter API and return response."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            },
        ) as response:
            if response.status != 200:
                raise Exception(f"API error: {response.status}")
            data = await response.json()
            return data["choices"][0]["message"]["content"]


@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    """Handle /start command."""
    await message.answer("Привет! Отправь мне сообщение, и я отвечу с помощью AI.")


@dp.message()
async def handle_message(message: Message) -> None:
    """Handle all text messages."""
    if not message.text:
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)

    try:
        response_text = await call_openrouter(message.text)
        await message.answer(response_text)
    except Exception as e:
        logging.error(f"OpenRouter error: {e}")
        await message.answer("⚠️ Ошибка AI, попробуй позже")


async def main() -> None:
    """Initialize and start the bot."""
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
