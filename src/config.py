from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    """
    Класс конфигурации приложения.
    Загружает и валидирует переменные окружения из файла .env.
    """
    BOT_TOKEN: SecretStr
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASS: str
    DB_NAME: str

    # extra='ignore' позволяет добавлять в .env переменные (например, для Docker),
    # которые не описаны в этом классе, не вызывая ошибок валидации.
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8", 
        extra="ignore"
    )

config = Settings()

"""
Формирует строку подключения к базе данных PostgreSQL (asyncpg).
Используется для инициализации движка SQLAlchemy.

Args:
    Нет.

Returns:
    str: URL подключения к БД.
"""
DATABASE_URL = f"postgresql+asyncpg://{config.DB_USER}:{config.DB_PASS}@{config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}"