from aiogram import Router, Bot
from aiogram.types import Message
from aiogram.filters import Command, CommandObject

from sqlalchemy.ext.asyncio import AsyncSession

from src.database.requests import topics, schedule as schedule_db
from src.functions.scheduler import load_schedule_jobs


router = Router()


@router.message(Command("set_schedule"))
async def set_schedule_handler(message: Message, command: CommandObject, session: AsyncSession, bot: Bot):
    """
    Устанавливает повторяющееся еженедельное расписание для предмета в текущем топике.
    Проверяет существование предмета, парсит аргументы времени и дня недели, 
    после чего обновляет задачи в планировщике.

    Args:
        message(Message): Объект сообщения Telegram.
        command(CommandObject): Объект команды с аргументами (день недели и временной интервал).
        session(AsyncSession): Сессия базы данных.
        bot(Bot): Объект бота для перезагрузки задач планировщика.

    Returns:
            None.
    """

    if command.args is None:
        await message.answer(
            "⚠️ Ошибка формата.\n"
            "Используйте: <code>/set_schedule Day(0-6) HH:MM-HH:MM</code>\n"
            "0 - Понедельник, 6 - Воскресенье.\n"
            "Пример: <code>/set_schedule 0 09:00-10:30</code>"
        )
        return

    # 1. Находим предмет
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    subject = await topics.get_subjects_by_thread_id(session, chat_id, thread_id)
    
    if not subject:
        await message.answer("Сначала создайте предмет командой /create_subject")
        return

    # Т.к. get_subjects_by_thread_id возвращает список, берем первый для упрощения или проверяем наличие
    subj = subject[0] if isinstance(subject, list) and subject else None
    if not subj:
        await message.answer("Сначала создайте предмет командой /create_subject")
        return

    # 2. Парсим аргументы
    try:
        args = command.args.split()
        day = int(args[0])
        times = args[1].split("-")
        start_time = times[0]
        end_time = times[1]
        
        if not (0 <= day <= 6):
            raise ValueError("Bad day")
            
        # 3. Добавляем в БД
        await schedule_db.add_schedule_item(session, subj.id, day, start_time, end_time)
        
        # 4. Обновляем шедулер (перезагружаем задачи)
        await load_schedule_jobs(bot)
        
        await message.answer(
            f"✅ Расписание добавлено для <b>{subj.title}</b>!\n"
            f"День: {day}, Время: {start_time} - {end_time}\n"
            f"Бот автоматически откроет очередь в начале и очистит в конце."
        )
        
    except Exception as e:
        await message.answer(f"Ошибка чтения данных. Проверьте формат.\n{e}")
