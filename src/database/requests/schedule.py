from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Schedule, Subject, OneTimeEvent
from src.logger import database_logger


async def get_today_schedule(session: AsyncSession, day_of_week: int):
    """
    Получает список записей еженедельного расписания на конкретный день недели.
    (Legacy функционал для повторяющегося расписания).

    Args:
        session(AsyncSession): Сессия базы данных.
        day_of_week(int): День недели (0 - Понедельник, 6 - Воскресенье).

    Returns:
        list[Schedule]: Список объектов расписания.
    """

    stmt = select(Schedule).join(Subject).where(Schedule.day_of_week == day_of_week)
    result = await session.execute(stmt)
    
    return result.scalars().all()


async def add_schedule_item(session: AsyncSession, subject_id: int, day: int, start: str, end: str):
    """
    Добавляет новую запись в еженедельное расписание.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.
        day(int): День недели (0-6).
        start(str): Время начала в формате "HH:MM".
        end(str): Время окончания в формате "HH:MM".

    Returns:
        None.
    """

    t_start = datetime.strptime(start, "%H:%M").time()
    t_end = datetime.strptime(end, "%H:%M").time()
    
    new_sch = Schedule(
        subject_id=subject_id,
        day_of_week=day,
        start_time=t_start,
        end_time=t_end
    )

    session.add(new_sch)
    await session.commit()


async def get_next_event(session: AsyncSession, subject_id: int):
    """
    Ищет ближайшее разовое событие (OneTimeEvent), которое начнется строго в будущем.
    Используется планировщиком для формирования уведомлений (например: "Запись открыта на [Дата]").

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.

    Returns:
        OneTimeEvent | None: Объект события или None, если будущих событий нет.
    """
 
    now = datetime.now()
    
    # Берем все события начиная с сегодня
    stmt = select(OneTimeEvent).where(
        OneTimeEvent.subject_id == subject_id,
        OneTimeEvent.event_date >= now.date()
    ).order_by(OneTimeEvent.event_date.asc(), OneTimeEvent.start_time.asc())
    
    result = await session.execute(stmt)
    events = result.scalars().all()
    
    for evt in events:
        start_dt = datetime.combine(evt.event_date, evt.start_time)
        if start_dt > now:
            return evt
            
    return None


async def get_actual_event(session: AsyncSession, subject_id: int):
    """
    Ищет актуальное событие (которое идет прямо сейчас или будет следующим).
    Используется командой /queue для отображения заголовка и статуса.
    Отличие от get_next_event: если пара идет прямо сейчас, эта функция её вернет.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.

    Returns:
        OneTimeEvent | None: Объект события или None, если актуальных событий нет (все прошли).
    """

    now = datetime.now()
    
    stmt = select(OneTimeEvent).where(
        OneTimeEvent.subject_id == subject_id,
        OneTimeEvent.event_date >= now.date()
    ).order_by(OneTimeEvent.event_date.asc(), OneTimeEvent.start_time.asc())
    
    result = await session.execute(stmt)
    events = result.scalars().all()
    
    for evt in events:
        end_dt = datetime.combine(evt.event_date, evt.end_time)
        
        if end_dt > now:
            return evt
            
    return None
