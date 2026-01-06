import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from src.config import config
from src.database.base import engine, Base, async_session_maker
from src.middlewares.logging import LoggingContextMiddleware
from src.middlewares.db import DbSessionMiddleware
from src.logger import bot_logger, error_logger
from src.functions.scheduler import start_scheduler

# Импортируем роутеры
from src.handlers import queue, topics_mgmt, schedule_mgmt, schedule_import, schedule_complex

async def on_startup():
    bot_logger.info("Проверка подключения к базе данных...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        bot_logger.info("База данных подключена, таблицы проверены.")
    except Exception as e:
        error_logger.critical(f"Ошибка подключения к БД: {e}")
        sys.exit(1)

async def main():
    bot_logger.info("Инициализация бота...")
    
    bot = Bot(
        token=config.BOT_TOKEN.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = Dispatcher()

    dp.update.outer_middleware(LoggingContextMiddleware())
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session_maker))

    # --- [ROUTERS] ---
    dp.include_router(topics_mgmt.router)     # /create_subject
    dp.include_router(schedule_mgmt.router)   # /set_schedule (простое недельное)
    dp.include_router(schedule_import.router) # /import_schedule (списком дат)
    dp.include_router(schedule_complex.router)# /add_course (генерация) <--- НОВЫЙ
    dp.include_router(queue.router)           # /queue

    await on_startup()
    await start_scheduler(bot)
    await bot.delete_webhook(drop_pending_updates=True)
    
    try:
        bot_logger.info("Бот запущен и готов к работе!")
        await dp.start_polling(bot)
    except Exception:
        error_logger.exception("Критическая ошибка в работе бота")
    finally:
        bot_logger.info("Остановка бота...")
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен пользователем")