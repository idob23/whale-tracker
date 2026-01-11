"""
Etherscan API клиент.

Документация: https://docs.etherscan.io/
Rate limit: 5 запросов/сек (бесплатный план)
"""

import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from src.blockchain.types import (
    BlockInfo,
    Chain,
    Transaction,
    TransactionType,
    TokenInfo,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class EtherscanClient:
    """
    Асинхронный клиент для Etherscan API V2.
    
    Поддерживает:
    - Получение транзакций блока
    - Получение транзакций адреса
    - Получение информации о токенах
    - Получение текущего номера блока
    """
    
    # API V2 использует единый URL с chainid
    BASE_URL_V2 = "https://api.etherscan.io/v2/api"
    
    # Chain IDs для разных сетей
    CHAIN_IDS = {
        Chain.ETHEREUM: 1,
        Chain.BSC: 56,
        Chain.ARBITRUM: 42161,
        Chain.BASE: 8453,
        Chain.OPTIMISM: 10,
    }
    
    # Fallback на старые URL для сетей без V2 поддержки
    LEGACY_URLS = {
        Chain.BSC: "https://api.bscscan.com/api",
        Chain.ARBITRUM: "https://api.arbiscan.io/api",
        Chain.BASE: "https://api.basescan.org/api",
        Chain.OPTIMISM: "https://api-optimistic.etherscan.io/api",
    }
    
    def __init__(
        self,
        api_key: str,
        chain: Chain = Chain.ETHEREUM,
        requests_per_second: float = 5.0,
    ) -> None:
        """
        Инициализация клиента.
        
        Args:
            api_key: API ключ Etherscan
            chain: Блокчейн для запросов
            requests_per_second: Лимит запросов в секунду
        """
        self.api_key = api_key
        self.chain = chain
        self.chain_id = self.CHAIN_IDS.get(chain, 1)
        
        # Используем V2 API для Ethereum, legacy для остальных
        if chain == Chain.ETHEREUM:
            self.base_url = self.BASE_URL_V2
            self.use_v2 = True
        else:
            self.base_url = self.LEGACY_URLS.get(chain, self.BASE_URL_V2)
            self.use_v2 = False
        
        self._rate_limit_delay = 1.0 / requests_per_second
        self._last_request_time = 0.0
        self._session: Optional[aiohttp.ClientSession] = None
        
        logger.info(f"Etherscan client initialized for {chain.value} (chainid={self.chain_id})")

    async def _get_session(self) -> aiohttp.ClientSession:
        """Получение или создание HTTP сессии."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={"Accept": "application/json"},
            )
        return self._session

    async def close(self) -> None:
        """Закрытие сессии."""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.debug("Etherscan session closed")

    async def _rate_limit(self) -> None:
        """Соблюдение rate limit."""
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < self._rate_limit_delay:
            await asyncio.sleep(self._rate_limit_delay - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _request(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Выполнение запроса к API.
        
        Args:
            params: Параметры запроса
            
        Returns:
            Ответ API
            
        Raises:
            Exception: При ошибке API
        """
        await self._rate_limit()
        
        params["apikey"] = self.api_key
        
        # Для V2 API добавляем chainid
        if self.use_v2:
            params["chainid"] = self.chain_id
        
        session = await self._get_session()
        
        async with session.get(self.base_url, params=params) as response:
            data = await response.json()
            
            if data.get("status") == "0" and data.get("message") != "No transactions found":
                error_msg = data.get("result", data.get("message", "Unknown error"))
                logger.error(f"Etherscan API error: {error_msg}")
                raise Exception(f"Etherscan API error: {error_msg}")
            
            return data

    async def get_latest_block_number(self) -> int:
        """
        Получение номера последнего блока.
        
        Returns:
            Номер последнего блока
        """
        data = await self._request({
            "module": "proxy",
            "action": "eth_blockNumber",
        })
        return int(data["result"], 16)

    async def get_block_by_number(self, block_number: int) -> Optional[BlockInfo]:
        """
        Получение информации о блоке.
        
        Args:
            block_number: Номер блока
            
        Returns:
            Информация о блоке
        """
        data = await self._request({
            "module": "proxy",
            "action": "eth_getBlockByNumber",
            "tag": hex(block_number),
            "boolean": "true",
        })
        
        result = data.get("result")
        if not result:
            return None
        
        return BlockInfo(
            number=int(result["number"], 16),
            hash=result["hash"],
            timestamp=datetime.fromtimestamp(int(result["timestamp"], 16)),
            transaction_count=len(result.get("transactions", [])),
            gas_used=int(result["gasUsed"], 16),
            gas_limit=int(result["gasLimit"], 16),
            base_fee=int(result["baseFeePerGas"], 16) if result.get("baseFeePerGas") else None,
        )

    async def get_block_transactions(
        self,
        block_number: int,
        min_value_wei: int = 0,
    ) -> list[Transaction]:
        """
        Получение транзакций блока.
        
        Args:
            block_number: Номер блока
            min_value_wei: Минимальное значение транзакции в Wei
            
        Returns:
            Список транзакций
        """
        data = await self._request({
            "module": "proxy",
            "action": "eth_getBlockByNumber",
            "tag": hex(block_number),
            "boolean": "true",
        })
        
        result = data.get("result")
        if not result or not result.get("transactions"):
            return []
        
        transactions = []
        block_timestamp = datetime.fromtimestamp(int(result["timestamp"], 16))
        
        for tx in result["transactions"]:
            value_wei = int(tx.get("value", "0x0"), 16)
            
            # Фильтрация по минимальному значению
            if value_wei < min_value_wei:
                continue
            
            transactions.append(Transaction(
                hash=tx["hash"],
                chain=self.chain,
                block_number=int(tx["blockNumber"], 16),
                timestamp=block_timestamp,
                from_address=tx["from"],
                to_address=tx.get("to") or "",
                value_wei=value_wei,
                value_native=Decimal(value_wei) / Decimal(10**18),
                gas_price=int(tx.get("gasPrice", "0x0"), 16),
                tx_type=TransactionType.CONTRACT_CALL if not tx.get("to") else TransactionType.TRANSFER,
                method_id=tx.get("input", "")[:10] if tx.get("input") and len(tx.get("input", "")) >= 10 else None,
            ))
        
        logger.debug(f"Block {block_number}: found {len(transactions)} transactions")
        return transactions

    async def get_normal_transactions(
        self,
        address: str,
        start_block: int = 0,
        end_block: int = 99999999,
        page: int = 1,
        offset: int = 100,
    ) -> list[Transaction]:
        """
        Получение обычных транзакций адреса.
        
        Args:
            address: Адрес кошелька
            start_block: Начальный блок
            end_block: Конечный блок
            page: Страница
            offset: Количество записей
            
        Returns:
            Список транзакций
        """
        data = await self._request({
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "page": page,
            "offset": offset,
            "sort": "desc",
        })
        
        result = data.get("result", [])
        if not isinstance(result, list):
            return []
        
        transactions = []
        for tx in result:
            value_wei = int(tx.get("value", "0"))
            
            transactions.append(Transaction(
                hash=tx["hash"],
                chain=self.chain,
                block_number=int(tx["blockNumber"]),
                timestamp=datetime.fromtimestamp(int(tx["timeStamp"])),
                from_address=tx["from"],
                to_address=tx.get("to") or "",
                value_wei=value_wei,
                value_native=Decimal(value_wei) / Decimal(10**18),
                gas_price=int(tx.get("gasPrice", "0")),
                gas_used=int(tx.get("gasUsed", "0")),
                tx_type=TransactionType.TRANSFER,
            ))
        
        return transactions

    async def get_token_transfers(
        self,
        address: Optional[str] = None,
        contract_address: Optional[str] = None,
        start_block: int = 0,
        end_block: int = 99999999,
        page: int = 1,
        offset: int = 100,
    ) -> list[Transaction]:
        """
        Получение ERC-20 токен-транзакций.
        
        Args:
            address: Адрес кошелька (опционально)
            contract_address: Адрес контракта токена (опционально)
            start_block: Начальный блок
            end_block: Конечный блок
            page: Страница
            offset: Количество записей
            
        Returns:
            Список токен-транзакций
        """
        params = {
            "module": "account",
            "action": "tokentx",
            "startblock": start_block,
            "endblock": end_block,
            "page": page,
            "offset": offset,
            "sort": "desc",
        }
        
        if address:
            params["address"] = address
        if contract_address:
            params["contractaddress"] = contract_address
        
        data = await self._request(params)
        
        result = data.get("result", [])
        if not isinstance(result, list):
            return []
        
        transactions = []
        for tx in result:
            decimals = int(tx.get("tokenDecimal", "18"))
            token_amount = Decimal(tx.get("value", "0")) / Decimal(10**decimals)
            
            token = TokenInfo(
                address=tx["contractAddress"],
                symbol=tx.get("tokenSymbol", "???"),
                name=tx.get("tokenName", "Unknown"),
                decimals=decimals,
            )
            
            transactions.append(Transaction(
                hash=tx["hash"],
                chain=self.chain,
                block_number=int(tx["blockNumber"]),
                timestamp=datetime.fromtimestamp(int(tx["timeStamp"])),
                from_address=tx["from"],
                to_address=tx.get("to") or "",
                value_wei=0,
                value_native=Decimal(0),
                token=token,
                token_amount=token_amount,
                tx_type=TransactionType.TOKEN_TRANSFER,
                gas_price=int(tx.get("gasPrice", "0")),
                gas_used=int(tx.get("gasUsed", "0")),
            ))
        
        return transactions

    async def get_eth_balance(self, address: str) -> Decimal:
        """
        Получение баланса ETH.
        
        Args:
            address: Адрес кошелька
            
        Returns:
            Баланс в ETH
        """
        data = await self._request({
            "module": "account",
            "action": "balance",
            "address": address,
            "tag": "latest",
        })
        
        balance_wei = int(data.get("result", "0"))
        return Decimal(balance_wei) / Decimal(10**18)

    async def get_eth_price(self) -> Decimal:
        """
        Получение текущей цены ETH в USD.
        
        Returns:
            Цена ETH в USD
        """
        data = await self._request({
            "module": "stats",
            "action": "ethprice",
        })
        
        result = data.get("result", {})
        return Decimal(result.get("ethusd", "0"))
