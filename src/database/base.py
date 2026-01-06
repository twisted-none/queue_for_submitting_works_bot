from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from src.config import DATABASE_URL


engine = create_async_engine(DATABASE_URL, echo=False)

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """
    Базовый класс для всех ORM-моделей SQLAlchemy.
    """

    pass


async def get_async_session():
    """
    Асинхронный генератор для получения сессии базы данных.
    Обеспечивает создание и автоматическое закрытие сессии после использования.

    Args:
        Нет.

    Returns:
        AsyncGenerator: Генератор, возвращающий активную сессию базы данных (AsyncSession).
    """

    async with async_session_maker() as session:
        yield session