import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from contextvars import ContextVar


tg_id_var = ContextVar("tg_id", default=None)


class UserIDFilter(logging.Filter):
    """
    Фильтр для добавления идентификатора пользователя Telegram в записи логов.
    """

    def filter(self, record):
        """
        Добавляет атрибут tg_id к объекту записи лога.

        Args:
            record(logging.LogRecord): Объект записи лога.

        Returns:
            bool: Всегда True, чтобы запись прошла через фильтр.
        """

        tg_id = tg_id_var.get()
        # Если ID нет, пишем System/Anon, если есть — ID
        record.tg_id = f"[User ID: {tg_id}]" if tg_id is not None else "[System]"
        return True


def set_tg_id(tg_id):
    """
    Устанавливает идентификатор пользователя в контекстную переменную для текущего потока выполнения.

    Args:
        tg_id(int | None): Идентификатор пользователя Telegram.

    Returns:
            None.
    """

    tg_id_var.set(tg_id)


def setup_logger(name, log_file, level=logging.INFO):
    """
    Настраивает и возвращает объект логгера с двумя хендлерами: RotatingFileHandler и StreamHandler.
    Применяет форматирование и фильтр UserIDFilter.

    Args:
        name(str): Имя логгера.
        log_file(str): Имя файла для сохранения логов (в папке logs).
        level(int): Уровень логирования (по умолчанию logging.INFO).

    Returns:
            logging.Logger: Настроенный объект логгера.
    """

    # Формат логов
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s %(tg_id)s - %(message)s")
    
    # Убедимся, что директория logs существует
    if not os.path.exists("logs"):
        os.makedirs("logs")
    
    # 1. Логирование в файл
    file_handler = RotatingFileHandler(f"logs/{log_file}", maxBytes=10*1024*1024, backupCount=5, encoding="utf-8")
    file_handler.setFormatter(formatter)

    # 2. Логирование в консоль (чтобы видеть в Docker logs)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Очищаем старые хендлеры, чтобы не дублировались при перезапуске
    if logger.hasHandlers():
        logger.handlers.clear()

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # Добавляем фильтр для tg_id
    logger.addFilter(UserIDFilter())

    return logger


# Создаем логгеры для разных модулей приложения
error_logger = setup_logger("error", "error.log", level=logging.ERROR)
middlewares_logger = setup_logger("middlewares", "middlewares.log")
functions_logger = setup_logger("functions", "functions.log")
handlers_logger = setup_logger("handlers", "handlers.log")
database_logger = setup_logger("database", "database.log")
bot_logger = setup_logger("bot", "bot.log")