from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command, CommandObject
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.requests import topics as topic_db
from src.texts import ADMIN


router = Router()


@router.message(Command("create_subject"))
async def create_subject_handler(message: Message, command: CommandObject, session: AsyncSession):
    """
    Создает новый учебный предмет (очередь) в текущем топике.
    Выполняет проверку на уникальность названия предмета внутри конкретного топика.

    Args:
        message(Message): Объект сообщения Telegram.
        command(CommandObject): Объект команды, содержащий название предмета в аргументах.
        session(AsyncSession): Сессия базы данных.

    Returns:
            None.
    """

    if command.args is None:
        await message.answer("Ошибка: введите название предмета.\nПример: <code>/create_subject Математика</code>")
        return

    title = command.args
    thread_id = message.message_thread_id
    chat_id = message.chat.id
    
    # Проверяем, не занят ли топик таким названием
    existing = await topic_db.get_subject_by_name(session, chat_id, thread_id, title)
    if existing:
        await message.answer(f"⚠️ Предмет <b>{existing.title}</b> уже существует.")
        return
        
    await topic_db.create_subject(session, title, chat_id, thread_id)
    await message.answer(ADMIN.SUBJECT_CREATED.format(title=title))


@router.message(Command("open"))
async def open_queue_handler(message: Message, session: AsyncSession):
    """
    Вручную переводит статус очереди в состояние "Открыта".
    Работает только в том случае, если в текущем топике настроен ровно один предмет.

    Args:
        message(Message): Объект сообщения Telegram.
        session(AsyncSession): Сессия базы данных.

    Returns:
            None.
    """

    thread_id = message.message_thread_id
    chat_id = message.chat.id
    
    # Получаем список. Если один — открываем.
    subjects = await topic_db.get_subjects_by_thread_id(session, chat_id, thread_id)
    
    if len(subjects) == 1:
        await topic_db.set_queue_status(session, subjects[0].id, True)
        await message.answer(f"🟢 Очередь на <b>{subjects[0].title}</b> открыта!")
    else:
        await message.answer("⚠️ В топике несколько предметов или их нет. Используйте автоматическое расписание.")


@router.message(Command("close"))
async def close_queue_handler(message: Message, session: AsyncSession):
    """
    Вручную переводит статус очереди в состояние "Закрыта".
    Работает только в том случае, если в текущем топике настроен ровно один предмет.

    Args:
        message(Message): Объект сообщения Telegram.
        session(AsyncSession): Сессия базы данных.

    Returns:
            None.
    """

    thread_id = message.message_thread_id
    chat_id = message.chat.id
    
    subjects = await topic_db.get_subjects_by_thread_id(session, chat_id, thread_id)
    
    if len(subjects) == 1:
        await topic_db.set_queue_status(session, subjects[0].id, False)
        await message.answer(f"🔴 Очередь на <b>{subjects[0].title}</b> закрыта!")
    else:
        await message.answer("⚠️ В топике несколько предметов или их нет.")
