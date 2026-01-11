"""
Whale Tracker - Главный модуль приложения.

Точка входа для запуска бота и всех компонентов системы.
"""

import asyncio
import signal
from typing import Optional

from loguru import logger

from src.config import settings
from src.utils.logger import setup_logger


class WhaleTracker:
    """
    Главный класс приложения Whale Tracker.
    
    Управляет жизненным циклом всех компонентов:
    - Blockchain Listener
    - Telegram Bot
    - Alert Engine
    - Database connections
    """

    def __init__(self) -> None:
        """Инициализация приложения."""
        self._shutdown_event: asyncio.Event = asyncio.Event()
        self._tasks: list[asyncio.Task] = []
        
        # Компоненты (будут инициализированы позже)
        self._bot = None
        self._blockchain_listener = None
        self._alert_engine = None

    async def start(self) -> None:
        """Запуск всех компонентов приложения."""
        logger.info("=" * 50)
        logger.info("🐋 Whale Tracker starting...")
        logger.info(f"Environment: {settings.app_env}")
        logger.info(f"Debug mode: {settings.debug}")
        logger.info("=" * 50)

        try:
            # 1. Инициализация базы данных
            await self._init_database()
            
            # 2. Инициализация Redis
            await self._init_redis()
            
            # 3. Запуск компонентов
            await self._start_components()
            
            logger.info("✅ All components started successfully")
            
            # Ожидание сигнала завершения
            await self._shutdown_event.wait()
            
        except Exception as e:
            logger.exception(f"Failed to start application: {e}")
            raise
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Graceful shutdown всех компонентов."""
        logger.info("🛑 Shutting down Whale Tracker...")
        
        # Отмена всех задач
        for task in self._tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        # Закрытие соединений
        await self._close_connections()
        
        logger.info("👋 Whale Tracker stopped")

    async def _init_database(self) -> None:
        """Инициализация подключения к PostgreSQL."""
        logger.info("📦 Initializing database connection...")
        # TODO: Спринт 2 - добавить реальное подключение
        logger.debug(f"Database URL: {settings.database_url[:30]}...")
        logger.info("✅ Database connection ready")

    async def _init_redis(self) -> None:
        """Инициализация подключения к Redis."""
        logger.info("📦 Initializing Redis connection...")
        # TODO: Спринт 2 - добавить реальное подключение
        logger.debug(f"Redis URL: {settings.redis_url}")
        logger.info("✅ Redis connection ready")

    async def _start_components(self) -> None:
        """Запуск всех компонентов приложения."""
        
        # Blockchain Listener
        if settings.enable_eth or settings.enable_bsc:
            logger.info("🔗 Starting Blockchain Listener...")
            # TODO: Спринт 1 - добавить BlockchainListener
            # self._tasks.append(
            #     asyncio.create_task(self._blockchain_listener.start())
            # )
            logger.info("✅ Blockchain Listener ready")
        
        # Alert Engine
        logger.info("🚨 Starting Alert Engine...")
        # TODO: Спринт 3 - добавить AlertEngine
        logger.info("✅ Alert Engine ready")
        
        # Telegram Bot
        logger.info("🤖 Starting Telegram Bot...")
        # TODO: Спринт 4 - добавить TelegramBot
        # self._tasks.append(
        #     asyncio.create_task(self._bot.start())
        # )
        logger.info("✅ Telegram Bot ready")

    async def _close_connections(self) -> None:
        """Закрытие всех соединений."""
        logger.info("Closing database connections...")
        # TODO: Закрыть соединения с БД и Redis
        logger.info("All connections closed")

    def handle_signal(self, sig: signal.Signals) -> None:
        """
        Обработчик сигналов ОС.
        
        Args:
            sig: Полученный сигнал
        """
        logger.info(f"Received signal {sig.name}")
        self._shutdown_event.set()


async def main() -> None:
    """Главная функция запуска приложения."""
    
    # Настройка логирования
    setup_logger(
        log_level=settings.log_level,
        log_file="logs/whale_tracker.log" if settings.is_production else None,
        json_logs=settings.is_production,
    )
    
    # Создание приложения
    app = WhaleTracker()
    
    # Регистрация обработчиков сигналов
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(
            sig,
            lambda s=sig: app.handle_signal(s)
        )
    
    # Запуск
    await app.start()


def run() -> None:
    """Entry point для запуска через консоль."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.exception(f"Application crashed: {e}")
        raise


if __name__ == "__main__":
    run()
