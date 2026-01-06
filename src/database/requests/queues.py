from sqlalchemy import select, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import QueueItem

from src.logger import database_logger


async def get_queue_list(session: AsyncSession, subject_id: int):
    """
    Возвращает список людей в очереди для конкретного предмета.
    Список отсортирован по времени записи (от раннего к позднему).

    Args:
        session(AsyncSession): Сессия базы данных для выполнения запроса.
        subject_id(int): ID предмета, для которого запрашивается очередь.

    Returns:
        list[QueueItem]: Список объектов записей в очереди.
    """

    stmt = select(QueueItem).where(
        QueueItem.subject_id == subject_id
    ).order_by(QueueItem.created_at.asc())
    
    result = await session.execute(stmt)
    queue = result.scalars().all()

    return list(queue)


async def add_user_to_queue(session: AsyncSession, user_id: int, user_name: str, subject_id: int) -> bool:
    """
    Добавляет пользователя в очередь, если его там еще нет.

    Args:
        session(AsyncSession): Сессия базы данных.
        user_id(int): Telegram ID пользователя.
        user_name(str): Имя пользователя для отображения в списке.
        subject_id(int): ID предмета.

    Returns:
        bool: True, если пользователь успешно добавлен. False, если пользователь уже состоит в очереди.
    """

    # 1. Проверяем, не стоит ли он уже
    stmt_check = select(QueueItem).where(
        and_(
            QueueItem.user_id == user_id,
            QueueItem.subject_id == subject_id
        )
    )
    result = await session.execute(stmt_check)

    if result.scalar_one_or_none():
        database_logger.debug(f"User {user_id} уже в очереди {subject_id}")
        return False

    # 2. Добавляем
    new_item = QueueItem(
        user_id=user_id,
        user_name=user_name,
        subject_id=subject_id
    )

    session.add(new_item)
    await session.commit()

    database_logger.info(f"User {user_id} записался в очередь {subject_id}")

    return True


async def remove_user_from_queue(session: AsyncSession, user_id: int, subject_id: int):
    """
    Удаляет конкретного пользователя из очереди по определенному предмету.

    Args:
        session(AsyncSession): Сессия базы данных.
        user_id(int): Telegram ID пользователя.
        subject_id(int): ID предмета.

    Returns:
        None.
    """
    stmt = delete(QueueItem).where(
        and_(
            QueueItem.user_id == user_id,
            QueueItem.subject_id == subject_id
        )
    )

    await session.execute(stmt)
    await session.commit()

    database_logger.info(f"User {user_id} удален из очереди {subject_id}")


async def clear_queue(session: AsyncSession, subject_id: int):
    """
    Полностью очищает очередь для указанного предмета.
    Обычно вызывается автоматически после окончания пары.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject_id(int): ID предмета.

    Returns:
        None.
    """
    stmt = delete(QueueItem).where(QueueItem.subject_id == subject_id)
    await session.execute(stmt)
    await session.commit()

    database_logger.warning(f"Очередь предмета {subject_id} полностью очищена!")
