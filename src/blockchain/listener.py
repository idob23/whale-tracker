"""
Blockchain Listener - мониторинг транзакций в реальном времени.

Отслеживает новые блоки и фильтрует крупные транзакции.
"""

import asyncio
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Callable, Optional

from src.blockchain.ethereum import EtherscanClient
from src.blockchain.prices import PriceFetcher
from src.blockchain.types import Chain, Transaction, NATIVE_TOKENS
from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ListenerConfig:
    """Конфигурация Listener."""
    chain: Chain
    min_value_usd: Decimal = Decimal("100000")  # $100K
    poll_interval: int = 12  # секунд (время блока ETH)
    max_blocks_behind: int = 5  # макс. отставание


class BlockchainListener:
    """
    Слушатель блокчейна для обнаружения крупных транзакций.
    
    Работает в режиме polling - периодически проверяет новые блоки.
    """
    
    def __init__(
        self,
        config: ListenerConfig,
        etherscan_client: EtherscanClient,
        price_fetcher: PriceFetcher,
        on_transaction: Optional[Callable[[Transaction], None]] = None,
    ) -> None:
        """
        Инициализация listener.
        
        Args:
            config: Конфигурация
            etherscan_client: Клиент Etherscan
            price_fetcher: Получатель цен
            on_transaction: Callback для новых транзакций
        """
        self.config = config
        self.etherscan = etherscan_client
        self.price_fetcher = price_fetcher
        self.on_transaction = on_transaction
        
        self._running = False
        self._last_block: Optional[int] = None
        self._processed_txs: set[str] = set()  # Для дедупликации
        self._max_processed_cache = 10000
        
        logger.info(f"BlockchainListener initialized for {config.chain.value}")
        logger.info(f"Min value: ${config.min_value_usd}")

    @property
    def is_running(self) -> bool:
        """Проверка, запущен ли listener."""
        return self._running

    async def start(self) -> None:
        """Запуск мониторинга."""
        if self._running:
            logger.warning("Listener already running")
            return
        
        self._running = True
        logger.info(f"Starting blockchain listener for {self.config.chain.value}...")
        
        # Получаем текущий блок
        try:
            self._last_block = await self.etherscan.get_latest_block_number()
            logger.info(f"Starting from block {self._last_block}")
        except Exception as e:
            logger.error(f"Failed to get latest block: {e}")
            self._running = False
            raise
        
        # Запускаем цикл мониторинга
        await self._monitoring_loop()

    async def stop(self) -> None:
        """Остановка мониторинга."""
        logger.info("Stopping blockchain listener...")
        self._running = False

    async def _monitoring_loop(self) -> None:
        """Главный цикл мониторинга."""
        while self._running:
            try:
                await self._check_new_blocks()
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
            
            await asyncio.sleep(self.config.poll_interval)

    async def _check_new_blocks(self) -> None:
        """Проверка новых блоков."""
        try:
            latest_block = await self.etherscan.get_latest_block_number()
        except Exception as e:
            logger.error(f"Failed to get latest block: {e}")
            return
        
        if self._last_block is None:
            self._last_block = latest_block
            return
        
        # Проверяем, есть ли новые блоки
        if latest_block <= self._last_block:
            return
        
        # Ограничиваем количество блоков для обработки
        blocks_behind = latest_block - self._last_block
        if blocks_behind > self.config.max_blocks_behind:
            logger.warning(f"Too many blocks behind ({blocks_behind}), skipping to latest")
            self._last_block = latest_block - self.config.max_blocks_behind
        
        # Обрабатываем новые блоки
        for block_num in range(self._last_block + 1, latest_block + 1):
            await self._process_block(block_num)
            self._last_block = block_num

    async def _process_block(self, block_number: int) -> None:
        """
        Обработка блока.
        
        Args:
            block_number: Номер блока
        """
        logger.debug(f"Processing block {block_number}")
        
        try:
            # Получаем цену нативного токена
            native_token = NATIVE_TOKENS.get(self.config.chain)
            if native_token:
                price_data = await self.price_fetcher.get_price(native_token.symbol)
                native_price = price_data.price_usd if price_data else Decimal(0)
            else:
                native_price = Decimal(0)
            
            # Минимальное значение в Wei для фильтрации
            if native_price > 0:
                min_value_native = self.config.min_value_usd / native_price
                min_value_wei = int(min_value_native * Decimal(10**18))
            else:
                min_value_wei = 0
            
            # Получаем транзакции блока
            transactions = await self.etherscan.get_block_transactions(
                block_number,
                min_value_wei=min_value_wei,
            )
            
            # Обрабатываем транзакции
            for tx in transactions:
                await self._process_transaction(tx, native_price)
                
        except Exception as e:
            logger.error(f"Failed to process block {block_number}: {e}")

    async def _process_transaction(
        self,
        tx: Transaction,
        native_price: Decimal,
    ) -> None:
        """
        Обработка транзакции.
        
        Args:
            tx: Транзакция
            native_price: Цена нативного токена
        """
        # Дедупликация
        if tx.hash in self._processed_txs:
            return
        
        # Рассчитываем USD значение
        tx.value_usd = tx.value_native * native_price
        
        # Проверяем порог
        if tx.total_value_usd < self.config.min_value_usd:
            return
        
        # Добавляем в обработанные
        self._processed_txs.add(tx.hash)
        self._cleanup_processed_cache()
        
        logger.info(
            f"🐋 Whale TX: {tx.value_native:.2f} {NATIVE_TOKENS[self.config.chain].symbol} "
            f"(${tx.value_usd:,.0f}) | {tx.hash[:16]}..."
        )
        
        # Вызываем callback
        if self.on_transaction:
            try:
                self.on_transaction(tx)
            except Exception as e:
                logger.error(f"Error in transaction callback: {e}")

    def _cleanup_processed_cache(self) -> None:
        """Очистка кеша обработанных транзакций."""
        if len(self._processed_txs) > self._max_processed_cache:
            # Удаляем половину кеша
            to_remove = list(self._processed_txs)[:self._max_processed_cache // 2]
            for tx_hash in to_remove:
                self._processed_txs.discard(tx_hash)

    async def get_whale_transactions(
        self,
        limit: int = 10,
    ) -> AsyncGenerator[Transaction, None]:
        """
        Генератор крупных транзакций.
        
        Args:
            limit: Максимальное количество транзакций
            
        Yields:
            Крупные транзакции
        """
        count = 0
        
        # Получаем цену
        native_token = NATIVE_TOKENS.get(self.config.chain)
        if native_token:
            price_data = await self.price_fetcher.get_price(native_token.symbol)
            native_price = price_data.price_usd if price_data else Decimal(0)
        else:
            native_price = Decimal(0)
        
        # Получаем последние блоки
        latest_block = await self.etherscan.get_latest_block_number()
        
        for block_num in range(latest_block, latest_block - 10, -1):
            if count >= limit:
                break
            
            try:
                transactions = await self.etherscan.get_block_transactions(block_num)
                
                for tx in transactions:
                    if count >= limit:
                        break
                    
                    tx.value_usd = tx.value_native * native_price
                    
                    if tx.total_value_usd >= self.config.min_value_usd:
                        count += 1
                        yield tx
                        
            except Exception as e:
                logger.error(f"Error getting block {block_num}: {e}")
                continue


async def create_eth_listener(
    on_transaction: Optional[Callable[[Transaction], None]] = None,
) -> BlockchainListener:
    """
    Создание listener для Ethereum.
    
    Args:
        on_transaction: Callback для транзакций
        
    Returns:
        Настроенный BlockchainListener
    """
    etherscan = EtherscanClient(
        api_key=settings.etherscan_api_key,
        chain=Chain.ETHEREUM,
    )
    
    price_fetcher = PriceFetcher(
        api_key=settings.coingecko_api_key,
    )
    
    config = ListenerConfig(
        chain=Chain.ETHEREUM,
        min_value_usd=Decimal(settings.alert_threshold_starter),
        poll_interval=settings.block_check_interval,
    )
    
    return BlockchainListener(
        config=config,
        etherscan_client=etherscan,
        price_fetcher=price_fetcher,
        on_transaction=on_transaction,
    )
