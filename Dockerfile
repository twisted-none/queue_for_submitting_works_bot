FROM python:3.11-slim

WORKDIR /app

# Устанавливаем системные зависимости (клиент postgres для бекапов)
RUN apt-get update && \
    apt-get install -y postgresql-client && \
    rm -rf /var/lib/apt/lists/*

# Устанавливаем зависимости Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код
COPY . .

# Запускаем
CMD ["python", "main.py"]