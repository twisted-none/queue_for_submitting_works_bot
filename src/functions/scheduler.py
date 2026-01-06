from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

from aiogram import Bot

from sqlalchemy import select

from src.database.base import async_session_maker
from src.database.models import OneTimeEvent
from src.functions.scheduler_tasks import task_open_queue, task_close_and_clear_queue
from src.functions.backup import create_backup
from src.logger import functions_logger


scheduler = AsyncIOScheduler(timezone="Europe/Moscow")


async def start_scheduler(bot: Bot):
    """
    Инициализирует и запускает планировщик задач (APScheduler).
    Добавляет системные задачи (бекап) и загружает расписание пар.

    Args:
        bot(Bot): Объект бота.

    Returns:
        None.
    """

    scheduler.add_job(create_backup, CronTrigger(hour=4, minute=0), id="sys_backup")

    await load_schedule_jobs(bot)

    scheduler.start()
    functions_logger.info("Scheduler запущен.")


async def load_schedule_jobs(bot: Bot):
    """
    Загружает расписание из базы данных (таблица OneTimeEvent) и создает задачи (Jobs) для открытия и закрытия очередей.
    
    Логика:
    - Открытие очереди ставится за 24 часа до начала пары.
    - Если время открытия уже прошло, но пара еще не закончилась — задача ставится на немедленное выполнение (через 5 сек).
    - Закрытие и очистка очереди ставятся на время окончания пары.

    Args:
        bot(Bot): Объект бота.

    Returns:
        None.
    """

    # Чистим старые
    for job in scheduler.get_jobs():
        if job.id.startswith(("evt_", "sch_")):
            job.remove()
            
    async with async_session_maker() as session:
        result_events = await session.execute(select(OneTimeEvent))
        events = result_events.scalars().all()
        
        count_events = 0
        now = datetime.now()
        
        for evt in events:
            start_dt = datetime.combine(evt.event_date, evt.start_time)
            end_dt = datetime.combine(evt.event_date, evt.end_time)
            
            # Время открытия = старт минус 1 день
            open_dt = start_dt - timedelta(days=1)

            # Если пара уже кончилась - игнор
            if end_dt < now:
                continue

            # --- ЛОГИКА ОТКРЫТИЯ ---
            
            # Вариант 1: Идеальный случай. До открытия еще есть время.
            if open_dt > now:
                scheduler.add_job(
                    task_open_queue,
                    trigger=DateTrigger(run_date=open_dt),
                    args=[bot, evt.subject_id],
                    id=f"evt_open_{evt.id}"
                )
            
            # Вариант 2: "ОПОЗДАЛИ". Время открытия прошло, но пара еще не закончилась.
            # (Например: пара завтра, открыть надо было час назад, а бот только включился).
            # Мы должны запустить задачу НЕМЕДЛЕННО (через 5 сек).
            elif open_dt <= now < end_dt:
                scheduler.add_job(
                    task_open_queue,
                    # Запускаем через 5 секунд после старта бота
                    trigger=DateTrigger(run_date=now + timedelta(seconds=5)),
                    args=[bot, evt.subject_id],
                    id=f"evt_open_now_{evt.id}"
                )

            # --- ЛОГИКА ЗАКРЫТИЯ ---
            if end_dt > now:
                scheduler.add_job(
                    task_close_and_clear_queue,
                    trigger=DateTrigger(run_date=end_dt),
                    args=[bot, evt.subject_id],
                    id=f"evt_close_{evt.id}"
                )
            count_events += 1
            
        functions_logger.info(f"Загружено событий: {count_events}")
