from datetime import datetime, timedelta
from aiogram import Router, Bot
from aiogram.types import Message
from aiogram.filters import Command, CommandObject

from sqlalchemy import delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.requests import topics
from src.database.models import OneTimeEvent
from src.functions.scheduler import load_schedule_jobs
from src.texts import ADMIN


router = Router()


# 1. ГЕНЕРАЦИЯ КУРСА
@router.message(Command("add_course"))
async def add_course_range_handler(message: Message, command: CommandObject, session: AsyncSession, bot: Bot):
    """
    Генерирует последовательность событий (пар) на заданный период времени с указанным интервалом.
    Автоматически создает предмет, если он еще не существует.

    Args:
        message(Message): Объект сообщения Telegram.
        command(CommandObject): Объект команды, содержащий аргументы (Название, Старт, Время, Интервал, Конец).
        session(AsyncSession): Сессия базы данных.
        bot(Bot): Объект бота для обновления задач планировщика.

    Returns:
            None.
    """

    args = command.args
    if not args:
        await message.answer(ADMIN.CMD_ADD_COURSE_ERROR)
        return

    parts = args.split()
    if len(parts) < 5:
        await message.answer(ADMIN.CMD_ADD_COURSE_ERROR)
        return

    try:
        end_date_str = parts[-1]
        interval_weeks = int(parts[-2])
        time_range = parts[-3]
        start_date_str = parts[-4]
        title = " ".join(parts[:-4])
        
        start_date = datetime.strptime(start_date_str, "%d.%m.%Y").date()
        end_date = datetime.strptime(end_date_str, "%d.%m.%Y").date()
        times = time_range.split("-")
        t_start = datetime.strptime(times[0], "%H:%M").time()
        t_end = datetime.strptime(times[1], "%H:%M").time()

        if end_date < start_date:
            await message.answer("⚠️ Дата конца не может быть раньше начала.")
            return

    except ValueError:
        await message.answer("⚠️ Ошибка формата. Проверьте дату (ДД.ММ.ГГГГ) и время.")
        return

    chat_id = message.chat.id
    thread_id = message.message_thread_id
    
    subject = await topics.get_subject_by_name(session, chat_id, thread_id, title)
    if not subject:
        subject = await topics.create_subject(session, title, chat_id, thread_id)
        await message.answer(ADMIN.SUBJECT_CREATED.format(title=title))

    events_count = 0
    current_date = start_date
    
    while current_date <= end_date:
        new_event = OneTimeEvent(
            subject_id=subject.id,
            event_date=current_date,
            start_time=t_start,
            end_time=t_end
        )
        session.add(new_event)
        events_count += 1
        current_date += timedelta(weeks=interval_weeks)

    await session.commit()
    await load_schedule_jobs(bot)

    await message.answer(
        ADMIN.COURSE_CREATED.format(
            title=title,
            start=start_date_str,
            end=end_date_str,
            interval=interval_weeks,
            count=events_count
        )
    )


# 2. ДОБАВИТЬ ОДНУ ПАРУ
@router.message(Command("add_event"))
async def add_single_event_handler(message: Message, command: CommandObject, session: AsyncSession, bot: Bot):
    """
    Добавляет одно разовое событие (пару) в расписание на конкретную дату.
    Используется для ручного добавления переносов или дополнительных занятий.

    Args:
        message(Message): Объект сообщения Telegram.
        command(CommandObject): Объект команды с аргументами (Название, Дата, Время).
        session(AsyncSession): Сессия базы данных.
        bot(Bot): Объект бота.

    Returns:
            None.
    """

    if not command.args:
        await message.answer(ADMIN.CMD_ADD_EVENT_ERROR)
        return

    parts = command.args.split()
    if len(parts) < 3:
        await message.answer(ADMIN.CMD_ADD_EVENT_ERROR)
        return

    try:
        time_range = parts[-1]
        date_str = parts[-2]
        title = " ".join(parts[:-2])

        event_date = datetime.strptime(date_str, "%d.%m.%Y").date()
        times = time_range.split("-")
        t_start = datetime.strptime(times[0], "%H:%M").time()
        t_end = datetime.strptime(times[1], "%H:%M").time()

    except ValueError:
        await message.answer("⚠️ Ошибка формата.")
        return

    chat_id = message.chat.id
    thread_id = message.message_thread_id

    subject = await topics.get_subject_by_name(session, chat_id, thread_id, title)
    if not subject:
        subject = await topics.create_subject(session, title, chat_id, thread_id)
        await message.answer(ADMIN.SUBJECT_CREATED.format(title=title))

    new_event = OneTimeEvent(
        subject_id=subject.id,
        event_date=event_date,
        start_time=t_start,
        end_time=t_end
    )
    session.add(new_event)
    await session.commit()
    await load_schedule_jobs(bot)

    await message.answer(
        ADMIN.EVENT_CREATED.format(title=title, date=date_str, time=time_range)
    )


# 3. УДАЛИТЬ ОДНУ ПАРУ
@router.message(Command("del_event"))
async def delete_single_event_handler(message: Message, command: CommandObject, session: AsyncSession, bot: Bot):
    """
    Удаляет записи о парах для конкретного предмета в указанную дату.
    Полезно для отмены занятий в праздничные дни.

    Args:
        message(Message): Объект сообщения Telegram.
        command(CommandObject): Объект команды с аргументами (Название, Дата).
        session(AsyncSession): Сессия базы данных.
        bot(Bot): Объект бота.

    Returns:
            None.
    """

    if not command.args:
        await message.answer(ADMIN.CMD_DEL_EVENT_ERROR)
        return

    parts = command.args.split()
    if len(parts) < 2:
        await message.answer(ADMIN.CMD_DEL_EVENT_ERROR)
        return

    try:
        date_str = parts[-1]
        title = " ".join(parts[:-1])
        event_date = datetime.strptime(date_str, "%d.%m.%Y").date()
    except ValueError:
        await message.answer("⚠️ Ошибка формата даты.")
        return

    chat_id = message.chat.id
    thread_id = message.message_thread_id

    subject = await topics.get_subject_by_name(session, chat_id, thread_id, title)
    if not subject:
        await message.answer(f"❌ Предмет '{title}' не найден.")
        return

    stmt = delete(OneTimeEvent).where(
        and_(
            OneTimeEvent.subject_id == subject.id,
            OneTimeEvent.event_date == event_date
        )
    )
    result = await session.execute(stmt)
    await session.commit()
    
    deleted_count = result.rowcount

    if deleted_count > 0:
        await load_schedule_jobs(bot)
        await message.answer(
            ADMIN.EVENT_DELETED.format(count=deleted_count, title=title, date=date_str)
        )
    else:
        await message.answer(
            ADMIN.EVENT_NOT_FOUND.format(title=title, date=date_str)
        )
