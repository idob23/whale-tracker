"""
Настройка логирования для Whale Tracker.

Использует loguru для структурированного логирования.
"""

import sys
from pathlib import Path
from typing import Optional

from loguru import logger


def setup_logger(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    json_logs: bool = False,
) -> None:
    """
    Настройка логгера.
    
    Args:
        log_level: Уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Путь к файлу логов (опционально)
        json_logs: Использовать JSON формат для логов
    """
    # Удаляем дефолтный handler
    logger.remove()

    # Формат для консоли
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # Формат для файла (более детальный)
    file_format = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
        "{level: <8} | "
        "{name}:{function}:{line} | "
        "{message} | "
        "{extra}"
    )

    # Консольный вывод
    logger.add(
        sys.stdout,
        format=console_format,
        level=log_level,
        colorize=True,
        backtrace=True,
        diagnose=True,
    )

    # Файловый вывод (если указан)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        if json_logs:
            # JSON формат для production
            logger.add(
                log_file,
                format="{message}",
                level=log_level,
                rotation="100 MB",
                retention="30 days",
                compression="gz",
                serialize=True,
            )
        else:
            # Обычный текстовый формат
            logger.add(
                log_file,
                format=file_format,
                level=log_level,
                rotation="50 MB",
                retention="14 days",
                compression="gz",
                backtrace=True,
                diagnose=True,
            )

    # Отдельный файл для ошибок
    if log_file:
        error_log = log_file.replace(".log", "_errors.log")
        logger.add(
            error_log,
            format=file_format,
            level="ERROR",
            rotation="20 MB",
            retention="30 days",
            compression="gz",
            backtrace=True,
            diagnose=True,
        )

    logger.info(f"Logger initialized with level: {log_level}")


def get_logger(name: str) -> "logger":
    """
    Получение логгера с контекстом.
    
    Args:
        name: Имя модуля/компонента
        
    Returns:
        Логгер с привязанным контекстом
    """
    return logger.bind(module=name)


# Примеры использования логгера:
#
# from src.utils.logger import get_logger
# logger = get_logger(__name__)
#
# logger.debug("Debug message")
# logger.info("Info message")
# logger.warning("Warning message")
# logger.error("Error message")
# logger.critical("Critical message")
#
# # С дополнительным контекстом
# logger.bind(user_id=123, wallet="0x...").info("User action")
#
# # Измерение времени
# with logger.catch():
#     risky_operation()
