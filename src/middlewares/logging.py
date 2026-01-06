from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from src.logger import set_tg_id, middlewares_logger


class LoggingContextMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        # Пытаемся получить юзера из события
        user: User = data.get("event_from_user")
        
        if user:
            # Устанавливаем ID в контекст логгера
            set_tg_id(user.id)
            middlewares_logger.info(f"Update received from {user.username} ({user.id}) | Event type: {type(event).__name__}")
        else:
            set_tg_id(None)
            middlewares_logger.debug(f"Update received without user | Event type: {type(event).__name__}")

        # Передаем управление дальше
        result = await handler(event, data)
        
        return result