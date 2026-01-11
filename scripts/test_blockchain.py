#!/usr/bin/env python3
"""
Тестовый скрипт для проверки Blockchain модуля.

Запуск:
    python -m scripts.test_blockchain

Или из корня проекта:
    python scripts/test_blockchain.py
"""

import asyncio
import sys
from decimal import Decimal
from pathlib import Path

# Добавляем корень проекта в path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.blockchain import (
    EtherscanClient,
    PriceFetcher,
    Chain,
    NATIVE_TOKENS,
)
from src.config import settings
from src.utils.logger import setup_logger, get_logger
from src.utils.formatters import format_address, format_usd, format_crypto

# Настройка логирования
setup_logger(log_level="DEBUG")
logger = get_logger(__name__)


async def test_etherscan_client():
    """Тест Etherscan API клиента."""
    logger.info("=" * 50)
    logger.info("Testing Etherscan Client")
    logger.info("=" * 50)
    
    client = EtherscanClient(
        api_key=settings.etherscan_api_key,
        chain=Chain.ETHEREUM,
    )
    
    try:
        # 1. Получение номера последнего блока
        logger.info("\n1. Getting latest block number...")
        block_number = await client.get_latest_block_number()
        logger.info(f"   Latest block: {block_number:,}")
        
        # 2. Получение информации о блоке
        logger.info(f"\n2. Getting block info for {block_number}...")
        block_info = await client.get_block_by_number(block_number)
        if block_info:
            logger.info(f"   Block hash: {block_info.hash[:20]}...")
            logger.info(f"   Transactions: {block_info.transaction_count}")
            logger.info(f"   Gas used: {block_info.gas_used:,}")
            logger.info(f"   Timestamp: {block_info.timestamp}")
        
        # 3. Получение транзакций блока
        logger.info(f"\n3. Getting transactions from block {block_number}...")
        transactions = await client.get_block_transactions(block_number)
        logger.info(f"   Found {len(transactions)} transactions")
        
        # Показываем топ-5 по сумме
        if transactions:
            sorted_txs = sorted(transactions, key=lambda x: x.value_wei, reverse=True)[:5]
            logger.info("\n   Top 5 transactions by value:")
            for i, tx in enumerate(sorted_txs, 1):
                logger.info(f"   {i}. {format_crypto(tx.value_native, 'ETH')} | {format_address(tx.hash)}")
        
        # 4. Получение цены ETH
        logger.info("\n4. Getting ETH price...")
        eth_price = await client.get_eth_price()
        logger.info(f"   ETH price: ${eth_price:,.2f}")
        
        # 5. Получение баланса известного кошелька (Vitalik)
        vitalik_address = "0xd8da6bf26964af9d7eed9e03e53415d37aa96045"
        logger.info(f"\n5. Getting balance for Vitalik ({format_address(vitalik_address)})...")
        balance = await client.get_eth_balance(vitalik_address)
        logger.info(f"   Balance: {format_crypto(balance, 'ETH')}")
        logger.info(f"   Value: {format_usd(float(balance * eth_price))}")
        
        logger.info("\n✅ Etherscan client test PASSED")
        
    except Exception as e:
        logger.error(f"\n❌ Etherscan client test FAILED: {e}")
        raise
    finally:
        await client.close()


async def test_price_fetcher():
    """Тест Price Fetcher."""
    logger.info("\n" + "=" * 50)
    logger.info("Testing Price Fetcher")
    logger.info("=" * 50)
    
    fetcher = PriceFetcher()
    
    try:
        # 1. Получение цены ETH
        logger.info("\n1. Getting ETH price...")
        eth_price = await fetcher.get_eth_price()
        logger.info(f"   ETH: ${eth_price:,.2f}")
        
        # 2. Получение цены BNB
        logger.info("\n2. Getting BNB price...")
        bnb_price = await fetcher.get_bnb_price()
        logger.info(f"   BNB: ${bnb_price:,.2f}")
        
        # 3. Получение нескольких цен одновременно
        logger.info("\n3. Getting multiple prices...")
        prices = await fetcher.get_prices(["ETH", "BNB"])
        for symbol, price_data in prices.items():
            change = price_data.price_change_24h or 0
            sign = "+" if change > 0 else ""
            logger.info(f"   {symbol}: ${price_data.price_usd:,.2f} ({sign}{change:.2f}%)")
        
        # 4. Проверка кеширования
        logger.info("\n4. Testing cache (second request should be instant)...")
        import time
        start = time.time()
        await fetcher.get_eth_price()
        elapsed = time.time() - start
        logger.info(f"   Cached request took: {elapsed*1000:.1f}ms")
        
        logger.info("\n✅ Price fetcher test PASSED")
        
    except Exception as e:
        logger.error(f"\n❌ Price fetcher test FAILED: {e}")
        raise
    finally:
        await fetcher.close()


async def test_whale_detection():
    """Тест обнаружения китов."""
    logger.info("\n" + "=" * 50)
    logger.info("Testing Whale Detection")
    logger.info("=" * 50)
    
    client = EtherscanClient(
        api_key=settings.etherscan_api_key,
        chain=Chain.ETHEREUM,
    )
    fetcher = PriceFetcher()
    
    try:
        # Получаем цену ETH
        eth_price = await fetcher.get_eth_price()
        logger.info(f"\nETH price: ${eth_price:,.2f}")
        
        # Порог $100K
        threshold_usd = Decimal("100000")
        threshold_eth = threshold_usd / eth_price
        logger.info(f"Threshold: ${threshold_usd:,} = {threshold_eth:.2f} ETH")
        
        # Сканируем последние 5 блоков
        latest_block = await client.get_latest_block_number()
        whale_txs = []
        
        logger.info(f"\nScanning blocks {latest_block - 4} to {latest_block}...")
        
        for block_num in range(latest_block - 4, latest_block + 1):
            transactions = await client.get_block_transactions(block_num)
            
            for tx in transactions:
                tx.value_usd = tx.value_native * eth_price
                if tx.value_usd >= threshold_usd:
                    whale_txs.append(tx)
        
        logger.info(f"\n🐋 Found {len(whale_txs)} whale transactions:")
        
        for tx in sorted(whale_txs, key=lambda x: x.value_usd, reverse=True)[:10]:
            logger.info(
                f"   • {format_crypto(tx.value_native, 'ETH')} ({format_usd(float(tx.value_usd), short=True)})"
                f" | {format_address(tx.from_address)} → {format_address(tx.to_address)}"
            )
        
        logger.info("\n✅ Whale detection test PASSED")
        
    except Exception as e:
        logger.error(f"\n❌ Whale detection test FAILED: {e}")
        raise
    finally:
        await client.close()
        await fetcher.close()


async def main():
    """Запуск всех тестов."""
    logger.info("🐋 Whale Tracker - Blockchain Module Tests")
    logger.info("=" * 50)
    
    try:
        await test_etherscan_client()
        await test_price_fetcher()
        await test_whale_detection()
        
        logger.info("\n" + "=" * 50)
        logger.info("✅ ALL TESTS PASSED!")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"\n❌ Tests failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
