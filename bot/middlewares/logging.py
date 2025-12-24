import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        user = event.from_user
        user_info = f"{user.id}:{user.username}" if user else "unknown"
        text_preview = event.text[:50] + "..." if event.text and len(event.text) > 50 else event.text
        logger.info(f"[{user_info}] {text_preview}")

        return await handler(event, data)
