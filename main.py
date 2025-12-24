import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import ErrorEvent

from config import settings
from bot.handlers import setup_routers
from bot.services.llm import llm_service

logger = logging.getLogger(__name__)


async def main() -> None:
    dp = Dispatcher()
    dp.include_router(setup_routers())
    dp.shutdown.register(llm_service.close)

    @dp.error()
    async def error_handler(event: ErrorEvent) -> None:
        logger.exception(f"Unhandled error: {event.exception}")

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
