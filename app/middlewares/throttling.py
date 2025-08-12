import time
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message

class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit
        self._last_time: Dict[int, float] = {}

    async def __call__(self, handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]], event: Message, data: Dict[str, Any]):
        user_id = event.from_user.id if event.from_user else 0
        now = time.monotonic()
        last = self._last_time.get(user_id, 0.0)
        if now - last < self.rate_limit:
            # Silently drop message to reduce spam
            return
        self._last_time[user_id] = now
        return await handler(event, data)
