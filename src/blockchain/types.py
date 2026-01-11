"""
Типы и модели данных для blockchain модуля.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class Chain(str, Enum):
    """Поддерживаемые блокчейны."""
    ETHEREUM = "ethereum"
    BSC = "bsc"
    ARBITRUM = "arbitrum"
    BASE = "base"
    OPTIMISM = "optimism"


class TransactionType(str, Enum):
    """Тип транзакции."""
    TRANSFER = "transfer"           # Обычный перевод ETH
    TOKEN_TRANSFER = "token"        # ERC-20 перевод
    CONTRACT_CALL = "contract"      # Вызов контракта
    NFT_TRANSFER = "nft"            # ERC-721/1155


@dataclass
class TokenInfo:
    """Информация о токене."""
    address: str
    symbol: str
    name: str
    decimals: int = 18
    
    def __hash__(self) -> int:
        return hash(self.address.lower())


@dataclass
class Transaction:
    """Транзакция блокчейна."""
    hash: str
    chain: Chain
    block_number: int
    timestamp: datetime
    
    from_address: str
    to_address: str
    
    # Значение в нативной валюте (ETH/BNB)
    value_wei: int
    value_native: Decimal
    
    # USD значение (рассчитывается отдельно)
    value_usd: Optional[Decimal] = None
    
    # Для токен-транзакций
    token: Optional[TokenInfo] = None
    token_amount: Optional[Decimal] = None
    token_value_usd: Optional[Decimal] = None
    
    # Газ
    gas_price: int = 0
    gas_used: int = 0
    
    # Тип транзакции
    tx_type: TransactionType = TransactionType.TRANSFER
    
    # Метаданные
    method_id: Optional[str] = None
    method_name: Optional[str] = None
    
    @property
    def total_value_usd(self) -> Decimal:
        """Общая стоимость транзакции в USD."""
        native = self.value_usd or Decimal(0)
        token = self.token_value_usd or Decimal(0)
        return native + token
    
    @property
    def explorer_url(self) -> str:
        """Ссылка на explorer."""
        explorers = {
            Chain.ETHEREUM: f"https://etherscan.io/tx/{self.hash}",
            Chain.BSC: f"https://bscscan.com/tx/{self.hash}",
            Chain.ARBITRUM: f"https://arbiscan.io/tx/{self.hash}",
            Chain.BASE: f"https://basescan.org/tx/{self.hash}",
            Chain.OPTIMISM: f"https://optimistic.etherscan.io/tx/{self.hash}",
        }
        return explorers.get(self.chain, f"https://etherscan.io/tx/{self.hash}")


@dataclass
class BlockInfo:
    """Информация о блоке."""
    number: int
    hash: str
    timestamp: datetime
    transaction_count: int
    gas_used: int
    gas_limit: int
    base_fee: Optional[int] = None


@dataclass
class PriceData:
    """Данные о цене токена."""
    symbol: str
    price_usd: Decimal
    price_change_24h: Optional[float] = None
    market_cap: Optional[Decimal] = None
    volume_24h: Optional[Decimal] = None
    last_updated: datetime = field(default_factory=datetime.utcnow)
    
    def is_stale(self, max_age_seconds: int = 60) -> bool:
        """Проверка актуальности цены."""
        age = (datetime.utcnow() - self.last_updated).total_seconds()
        return age > max_age_seconds


# Маппинг нативных токенов по сетям
NATIVE_TOKENS = {
    Chain.ETHEREUM: TokenInfo(
        address="0x0000000000000000000000000000000000000000",
        symbol="ETH",
        name="Ethereum",
        decimals=18,
    ),
    Chain.BSC: TokenInfo(
        address="0x0000000000000000000000000000000000000000",
        symbol="BNB",
        name="BNB",
        decimals=18,
    ),
    Chain.ARBITRUM: TokenInfo(
        address="0x0000000000000000000000000000000000000000",
        symbol="ETH",
        name="Ethereum",
        decimals=18,
    ),
    Chain.BASE: TokenInfo(
        address="0x0000000000000000000000000000000000000000",
        symbol="ETH",
        name="Ethereum",
        decimals=18,
    ),
    Chain.OPTIMISM: TokenInfo(
        address="0x0000000000000000000000000000000000000000",
        symbol="ETH",
        name="Ethereum",
        decimals=18,
    ),
}

# CoinGecko ID для нативных токенов
COINGECKO_IDS = {
    "ETH": "ethereum",
    "BNB": "binancecoin",
    "MATIC": "matic-network",
    "AVAX": "avalanche-2",
    "SOL": "solana",
}
