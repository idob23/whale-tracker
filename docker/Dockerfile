# ============================================
# Whale Tracker - Dockerfile
# ============================================
FROM python:3.11-slim

# Метаданные
LABEL maintainer="Whale Tracker Team"
LABEL description="Telegram-бот для мониторинга криптовалютных китов"

# Переменные окружения
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Рабочая директория
WORKDIR /app

# Системные зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Копируем зависимости
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем код
COPY src/ ./src/
COPY data/ ./data/
COPY alembic.ini .

# Создаём директорию для логов
RUN mkdir -p /app/logs

# Создаём непривилегированного пользователя
RUN useradd --create-home --shell /bin/bash whale && \
    chown -R whale:whale /app
USER whale

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Запуск
CMD ["python", "-m", "src.main"]
