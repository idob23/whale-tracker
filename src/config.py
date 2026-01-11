"""
Конфигурация приложения Whale Tracker.

Использует pydantic-settings для валидации переменных окружения.
"""

from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Основные настройки приложения."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==========================================
    # Application
    # ==========================================
    app_env: str = Field(default="development", description="Окружение приложения")
    debug: bool = Field(default=False, description="Режим отладки")
    log_level: str = Field(default="INFO", description="Уровень логирования")

    # ==========================================
    # Telegram
    # ==========================================
    telegram_bot_token: Optional[str] = Field(default=None, description="Токен Telegram бота")
    telegram_channel_id: Optional[int] = Field(default=None, description="ID канала для алертов")
    telegram_admin_id: Optional[int] = Field(default=None, description="ID администратора")

    # ==========================================
    # Database
    # ==========================================
    database_url: str = Field(
        default="postgresql+asyncpg://whale:whale_password@localhost:5432/whale_tracker",
        description="URL подключения к PostgreSQL",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="URL подключения к Redis",
    )

    # ==========================================
    # Blockchain APIs
    # ==========================================
    etherscan_api_key: Optional[str] = Field(default=None, description="API ключ Etherscan")
    bscscan_api_key: Optional[str] = Field(default=None, description="API ключ BscScan")
    alchemy_api_key: Optional[str] = Field(default=None, description="API ключ Alchemy")
    alchemy_eth_url: Optional[str] = Field(default=None, description="Alchemy ETH HTTP URL")
    alchemy_eth_ws: Optional[str] = Field(default=None, description="Alchemy ETH WebSocket URL")

    # ==========================================
    # Price APIs
    # ==========================================
    coingecko_api_key: Optional[str] = Field(default=None, description="API ключ CoinGecko")

    # ==========================================
    # Alert Thresholds (USD)
    # ==========================================
    alert_threshold_public: int = Field(
        default=1_000_000,
        description="Порог для публичного канала ($)",
    )
    alert_threshold_starter: int = Field(
        default=100_000,
        description="Порог для Starter подписки ($)",
    )
    alert_threshold_pro: int = Field(
        default=10_000,
        description="Порог для Pro подписки ($)",
    )

    # ==========================================
    # Rate Limiting
    # ==========================================
    max_alerts_per_minute: int = Field(
        default=20,
        description="Максимум алертов в минуту",
    )
    block_check_interval: int = Field(
        default=12,
        description="Интервал проверки блоков (сек)",
    )

    # ==========================================
    # Features
    # ==========================================
    enable_eth: bool = Field(default=True, description="Включить Ethereum")
    enable_bsc: bool = Field(default=True, description="Включить BSC")
    enable_websocket: bool = Field(default=True, description="Использовать WebSocket")

    # ==========================================
    # Validators
    # ==========================================
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Валидация уровня логирования."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper_v = v.upper()
        if upper_v not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return upper_v

    @field_validator("app_env")
    @classmethod
    def validate_app_env(cls, v: str) -> str:
        """Валидация окружения."""
        valid_envs = {"development", "production", "testing"}
        lower_v = v.lower()
        if lower_v not in valid_envs:
            raise ValueError(f"app_env must be one of {valid_envs}")
        return lower_v

    # ==========================================
    # Properties
    # ==========================================
    @property
    def is_production(self) -> bool:
        """Проверка на production окружение."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Проверка на development окружение."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """
    Получение настроек с кешированием.
    
    Returns:
        Settings: Объект настроек приложения.
    """
    return Settings()


# Экспортируем для удобства
settings = get_settings()
