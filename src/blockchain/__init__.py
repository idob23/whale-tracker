"""
Blockchain модуль - работа с блокчейнами.

Компоненты:
- EtherscanClient: API клиент для Etherscan/BscScan
- PriceFetcher: Получение цен токенов
- BlockchainListener: Мониторинг транзакций в реальном времени
"""

from src.blockchain.ethereum import EtherscanClient
from src.blockchain.listener import BlockchainListener, ListenerConfig, create_eth_listener
from src.blockchain.prices import PriceFetcher
from src.blockchain.types import (
    BlockInfo,
    Chain,
    COINGECKO_IDS,
    NATIVE_TOKENS,
    PriceData,
    TokenInfo,
    Transaction,
    TransactionType,
)

__all__ = [
    # Clients
    "EtherscanClient",
    "PriceFetcher",
    # Listener
    "BlockchainListener",
    "ListenerConfig",
    "create_eth_listener",
    # Types
    "Chain",
    "Transaction",
    "TransactionType",
    "TokenInfo",
    "BlockInfo",
    "PriceData",
    "NATIVE_TOKENS",
    "COINGECKO_IDS",
]
