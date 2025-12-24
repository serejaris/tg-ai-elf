from collections import defaultdict
from time import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

from config import settings


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self):
        self._limits: dict[int, list[float]] = defaultdict(list)

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        user_id = event.from_user.id if event.from_user else 0

        if self._is_limited(user_id):
            await event.answer("⏳ Слишком много сообщений. Подожди минуту.")
            return

        return await handler(event, data)

    def _is_limited(self, user_id: int) -> bool:
        now = time()
        window = settings.rate_limit_window
        limit = settings.rate_limit_messages

        self._limits[user_id] = [t for t in self._limits[user_id] if now - t < window]

        if len(self._limits[user_id]) >= limit:
            return True

        self._limits[user_id].append(now)
        return False
