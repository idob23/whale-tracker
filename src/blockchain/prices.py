"""
Price Fetcher - получение цен криптовалют.

Использует CoinGecko API (бесплатный план: 30 запросов/мин).
Fallback на Etherscan для ETH.
"""

import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Optional

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from src.blockchain.types import COINGECKO_IDS, PriceData
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PriceFetcher:
    """
    Получение цен криптовалют.
    
    Источники:
    - CoinGecko API (основной)
    - Кеширование на 60 секунд
    """
    
    COINGECKO_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_ttl: int = 60,
    ) -> None:
        """
        Инициализация.
        
        Args:
            api_key: API ключ CoinGecko (опционально для бесплатного плана)
            cache_ttl: Время жизни кеша в секундах
        """
        self.api_key = api_key
        self.cache_ttl = cache_ttl
        self._cache: dict[str, PriceData] = {}
        self._session: Optional[aiohttp.ClientSession] = None
        self._rate_limit_delay = 2.1  # ~30 req/min
        self._last_request_time = 0.0
        
        logger.info("PriceFetcher initialized")

    async def _get_session(self) -> aiohttp.ClientSession:
        """Получение HTTP сессии."""
        if self._session is None or self._session.closed:
            headers = {"Accept": "application/json"}
            if self.api_key:
                headers["x-cg-demo-api-key"] = self.api_key
            
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers=headers,
            )
        return self._session

    async def close(self) -> None:
        """Закрытие сессии."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def _rate_limit(self) -> None:
        """Соблюдение rate limit."""
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < self._rate_limit_delay:
            await asyncio.sleep(self._rate_limit_delay - elapsed)
        self._last_request_time = asyncio.get_event_loop().time()

    def _get_from_cache(self, symbol: str) -> Optional[PriceData]:
        """Получение цены из кеша."""
        cached = self._cache.get(symbol.upper())
        if cached and not cached.is_stale(self.cache_ttl):
            return cached
        return None

    def _save_to_cache(self, price_data: PriceData) -> None:
        """Сохранение цены в кеш."""
        self._cache[price_data.symbol.upper()] = price_data

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _coingecko_request(self, endpoint: str, params: dict = None) -> dict:
        """
        Запрос к CoinGecko API.
        
        Args:
            endpoint: Эндпоинт API
            params: Параметры запроса
            
        Returns:
            Ответ API
        """
        await self._rate_limit()
        
        session = await self._get_session()
        url = f"{self.COINGECKO_URL}/{endpoint}"
        
        async with session.get(url, params=params) as response:
            if response.status == 429:
                logger.warning("CoinGecko rate limit hit, waiting...")
                await asyncio.sleep(60)
                raise Exception("Rate limit exceeded")
            
            response.raise_for_status()
            return await response.json()

    async def get_price(self, symbol: str) -> Optional[PriceData]:
        """
        Получение цены токена по символу.
        
        Args:
            symbol: Символ токена (ETH, BNB, etc.)
            
        Returns:
            Данные о цене или None
        """
        symbol = symbol.upper()
        
        # Проверка кеша
        cached = self._get_from_cache(symbol)
        if cached:
            logger.debug(f"Price for {symbol} from cache: ${cached.price_usd}")
            return cached
        
        # Получение ID для CoinGecko
        coingecko_id = COINGECKO_IDS.get(symbol)
        if not coingecko_id:
            logger.warning(f"Unknown symbol: {symbol}, no CoinGecko mapping")
            return None
        
        try:
            data = await self._coingecko_request(
                f"simple/price",
                {
                    "ids": coingecko_id,
                    "vs_currencies": "usd",
                    "include_24hr_change": "true",
                    "include_market_cap": "true",
                    "include_24hr_vol": "true",
                },
            )
            
            if coingecko_id not in data:
                logger.warning(f"No price data for {symbol}")
                return None
            
            token_data = data[coingecko_id]
            price_data = PriceData(
                symbol=symbol,
                price_usd=Decimal(str(token_data["usd"])),
                price_change_24h=token_data.get("usd_24h_change"),
                market_cap=Decimal(str(token_data.get("usd_market_cap", 0))) if token_data.get("usd_market_cap") else None,
                volume_24h=Decimal(str(token_data.get("usd_24h_vol", 0))) if token_data.get("usd_24h_vol") else None,
                last_updated=datetime.utcnow(),
            )
            
            self._save_to_cache(price_data)
            logger.info(f"Price for {symbol}: ${price_data.price_usd}")
            
            return price_data
            
        except Exception as e:
            logger.error(f"Failed to get price for {symbol}: {e}")
            return None

    async def get_prices(self, symbols: list[str]) -> dict[str, PriceData]:
        """
        Получение цен нескольких токенов.
        
        Args:
            symbols: Список символов
            
        Returns:
            Словарь symbol -> PriceData
        """
        result = {}
        
        # Сначала проверим кеш
        symbols_to_fetch = []
        for symbol in symbols:
            cached = self._get_from_cache(symbol)
            if cached:
                result[symbol.upper()] = cached
            else:
                symbols_to_fetch.append(symbol)
        
        if not symbols_to_fetch:
            return result
        
        # Получаем CoinGecko IDs
        ids_to_fetch = []
        symbol_to_id = {}
        for symbol in symbols_to_fetch:
            coingecko_id = COINGECKO_IDS.get(symbol.upper())
            if coingecko_id:
                ids_to_fetch.append(coingecko_id)
                symbol_to_id[coingecko_id] = symbol.upper()
        
        if not ids_to_fetch:
            return result
        
        try:
            data = await self._coingecko_request(
                "simple/price",
                {
                    "ids": ",".join(ids_to_fetch),
                    "vs_currencies": "usd",
                    "include_24hr_change": "true",
                },
            )
            
            for coingecko_id, token_data in data.items():
                symbol = symbol_to_id.get(coingecko_id)
                if symbol and "usd" in token_data:
                    price_data = PriceData(
                        symbol=symbol,
                        price_usd=Decimal(str(token_data["usd"])),
                        price_change_24h=token_data.get("usd_24h_change"),
                        last_updated=datetime.utcnow(),
                    )
                    self._save_to_cache(price_data)
                    result[symbol] = price_data
                    
        except Exception as e:
            logger.error(f"Failed to get prices: {e}")
        
        return result

    async def get_eth_price(self) -> Decimal:
        """
        Получение цены ETH.
        
        Returns:
            Цена ETH в USD
        """
        price_data = await self.get_price("ETH")
        if price_data:
            return price_data.price_usd
        return Decimal(0)

    async def get_bnb_price(self) -> Decimal:
        """
        Получение цены BNB.
        
        Returns:
            Цена BNB в USD
        """
        price_data = await self.get_price("BNB")
        if price_data:
            return price_data.price_usd
        return Decimal(0)

    def clear_cache(self) -> None:
        """Очистка кеша цен."""
        self._cache.clear()
        logger.debug("Price cache cleared")
