from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import Subject
from src.logger import database_logger


async def get_subjects_by_thread_id(session: AsyncSession, chat_id: int, thread_id: int | None):
    """
    Возвращает список всех предметов, настроенных в данном топике.

    Args:
        session(AsyncSession): Сессия базы данных.
        chat_id(int): ID чата (группы).
        thread_id(int | None): ID топика (message_thread_id) или None, если это общий чат.

    Returns:
        list[Subject]: Список объектов предметов.
    """

    stmt = select(Subject).where(
        Subject.chat_id == chat_id,
        Subject.message_thread_id == thread_id
    )

    result = await session.execute(stmt)

    return result.scalars().all()


async def get_subject_by_id(session: AsyncSession, subject_id: int):
    """
    Получает объект предмета по его уникальному ID (Primary Key).

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.

    Returns:
        Subject | None: Объект предмета или None, если не найден.

    """

    return await session.get(Subject, subject_id)


async def get_subject_by_name(session: AsyncSession, chat_id: int, thread_id: int | None, title: str):
    """
    Ищет предмет по названию внутри конкретного топика.
    Используется для проверки уникальности имени перед созданием.

    Args:
        session(AsyncSession): Сессия базы данных.
        chat_id(int): ID чата.
        thread_id(int | None): ID топика.
        title(str): Название предмета.

    Returns:
        Subject | None: Объект предмета или None, если не найден.
    """

    stmt = select(Subject).where(
        Subject.chat_id == chat_id,
        Subject.message_thread_id == thread_id,
        Subject.title == title
    )

    result = await session.execute(stmt)

    return result.scalar_one_or_none()


async def create_subject(session: AsyncSession, title: str, chat_id: int, thread_id: int | None):
    """
    Создает новый предмет в базе данных.

    Args:
        session(AsyncSession): Сессия базы данных.
        title(str): Название предмета.
        chat_id(int): ID чата.
        thread_id(int | None): ID топика.

    Returns:
        Subject: Объект созданного предмета.
    """

    new_subject = Subject(title=title, chat_id=chat_id, message_thread_id=thread_id)
    session.add(new_subject)

    await session.commit()

    database_logger.info(f"Создан предмет: {title}")

    return new_subject


async def set_queue_status(session: AsyncSession, subject_id: int, is_open: bool):
    """
    Изменяет статус очереди (открыта/закрыта) для указанного предмета.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.
        is_open(bool): True для открытия очереди, False для закрытия.

    Returns:
        None.
    """

    stmt = update(Subject).where(Subject.id == subject_id).values(is_queue_open=is_open)

    await session.execute(stmt)
    await session.commit()


async def set_active_message_id(session: AsyncSession, subject_id: int, message_id: int | None):
    """
    Сохраняет или очищает ID сообщения с кнопкой записи (активного сообщения).
    Это необходимо для возможности удалить сообщение после окончания пары.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.
        message_id(int | None): ID сообщения в Telegram или None, если сообщение удалено.

    Returns:
        None.
    """

    stmt = update(Subject).where(Subject.id == subject_id).values(active_message_id=message_id)

    await session.execute(stmt)
    await session.commit()
