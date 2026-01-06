import os
import subprocess
import gzip
from datetime import datetime

from src.config import config
from src.logger import functions_logger


BACKUP_DIR = "/app/backups" # Путь внутри контейнера
MAX_BACKUPS = 30


def cleanup_old_backups():
    """
    Проверяет папку с бекапами и удаляет самые старые файлы,
    если общее количество превышает установленный лимит (MAX_BACKUPS).

    Args:
        None.

    Returns:
        None.
    """

    if not os.path.exists(BACKUP_DIR):
        return

    # Ищем файлы .gz
    backups = [os.path.join(BACKUP_DIR, f) for f in os.listdir(BACKUP_DIR) if f.endswith(".sql.gz")]
    backups.sort(key=os.path.getctime)

    while len(backups) > MAX_BACKUPS:
        oldest_backup = backups.pop(0)
        try:
            os.remove(oldest_backup)
            functions_logger.info(f"Удален старый бекап: {oldest_backup}")
        except Exception as e:
            functions_logger.error(f"Ошибка при удалении старого бекапа {oldest_backup}: {e}")


def create_backup():
    """
    Создаёт полный дамп базы данных PostgreSQL с помощью утилиты pg_dump,
    сжимает его в формат gzip и сохраняет в директорию бекапов.
    Также инициирует очистку старых бекапов.

    Args:
        Нет.

    Returns:
        None.
    """
    
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{config.DB_NAME}_{timestamp}.sql.gz"
    filepath = os.path.join(BACKUP_DIR, filename)

    functions_logger.info("Начало создания бекапа БД...")

    # Формируем переменные окружения для pg_dump (чтобы не передавать пароль в открытом виде в команде)
    env = os.environ.copy()
    env["PGPASSWORD"] = config.DB_PASS

    # Команда: pg_dump -h host -U user dbname
    cmd = ["pg_dump", "-h", config.DB_HOST, "-U", config.DB_USER, config.DB_NAME]

    try:
        with gzip.open(filepath, "wb") as f_out:
            # Запускаем процесс, перенаправляя вывод прямо в файл gzip
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            # Читаем вывод и пишем в файл
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                raise RuntimeError(f"pg_dump error: {stderr.decode()}")
            
            f_out.write(stdout)

        functions_logger.info(f"Бекап успешно создан: {filename}")
        
        # Чистим старые
        cleanup_old_backups()
        
    except Exception as e:
        functions_logger.error(f"Ошибка создания бекапа: {e}")
        # Если файл создался пустым или битым — удаляем
        if os.path.exists(filepath):
            os.remove(filepath)
