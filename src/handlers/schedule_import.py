import re
from datetime import datetime

from aiogram import Router, Bot
from aiogram.types import Message
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.requests import topics
from src.database.models import OneTimeEvent
from src.functions.scheduler import load_schedule_jobs


router = Router()


@router.message(Command("import_schedule"))
async def import_schedule_handler(message: Message, session: AsyncSession, bot: Bot):
    """
    Массово импортирует расписание из текстового сообщения. 
    Парсит строки формата "ДД.ММ ЧЧ:ММ-ЧЧ:ММ Название" и создает разовые события в базе данных.
    Автоматически создает предмет, если его не существовало ранее в текущем топике.

    Args:
        message(Message): Объект сообщения Telegram, содержащий текст для импорта.
        session(AsyncSession): Сессия базы данных.
        bot(Bot): Объект бота для вызова перезагрузки задач планировщика.

    Returns:
            None.
    """

    text = message.text.replace("/import_schedule", "").strip()
    if not text:
        await message.answer("⚠️ Пришлите расписание после команды.\nПример:\n<code>/import_schedule\n25.10 09:00-10:30 Лекция\n01.11 09:00-10:30 Лаба</code>")
        return

    lines = text.split("\n")
    added_count = 0
    errors = []
    
    current_year = datetime.now().year
    
    chat_id = message.chat.id
    thread_id = message.message_thread_id

    # Регулярка: 25.10   09:00-10:30   Название
    pattern = re.compile(r"(\d{1,2}\.\d{1,2})\s+(\d{1,2}:\d{2})-(\d{1,2}:\d{2})\s+(.+)")

    for line in lines:
        line = line.strip()
        if not line: continue
        
        match = pattern.match(line)
        if not match:
            errors.append(f"Неверный формат: {line}")
            continue

        date_str, start_str, end_str, subject_title = match.groups()
        
        try:
            # 1. Парсим дату и время
            dt_date = datetime.strptime(f"{date_str}.{current_year}", "%d.%m.%Y").date()
            t_start = datetime.strptime(start_str, "%H:%M").time()
            t_end = datetime.strptime(end_str, "%H:%M").time()
            
            # 2. Ищем или создаем предмет
            # Пытаемся найти предмет с таким названием в этом топике
            subject = await topics.get_subject_by_name(session, chat_id, thread_id, subject_title)
            
            if not subject:
                # Если предмета нет — создаем его автоматически!
                subject = await topics.create_subject(session, subject_title, chat_id, thread_id)
            
            # 3. Создаем OneTimeEvent
            new_event = OneTimeEvent(
                subject_id=subject.id,
                event_date=dt_date,
                start_time=t_start,
                end_time=t_end
            )
            session.add(new_event)
            added_count += 1
            
        except Exception as e:
            errors.append(f"Ошибка в строке '{line}': {e}")

    await session.commit()
    
    # Перезагружаем планировщик
    await load_schedule_jobs(bot)

    response = f"✅ Успешно добавлено событий: {added_count}\n"
    if errors:
        response += "\n⚠️ Ошибки:\n" + "\n".join(errors[:10])
    
    await message.answer(response)
