from aiogram import Router

from bot.middlewares.rate_limit import RateLimitMiddleware
from bot.middlewares.logging import LoggingMiddleware
from . import commands, messages


def setup_routers() -> Router:
    router = Router()
    router.message.middleware(LoggingMiddleware())
    router.message.middleware(RateLimitMiddleware())
    router.include_router(commands.router)
    router.include_router(messages.router)
    return router
