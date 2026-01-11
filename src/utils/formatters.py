"""
Утилиты форматирования для Whale Tracker.

Форматирование чисел, адресов, сумм и времени.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Union


def format_address(address: str, chars: int = 4) -> str:
    """
    Сокращение адреса кошелька.
    
    Args:
        address: Полный адрес (0x...)
        chars: Количество символов в начале и конце
        
    Returns:
        Сокращённый адрес (0x1234...abcd)
        
    Example:
        >>> format_address("0x1234567890abcdef1234567890abcdef12345678")
        '0x1234...5678'
    """
    if not address or len(address) < chars * 2 + 4:
        return address
    return f"{address[:chars + 2]}...{address[-chars:]}"


def format_usd(amount: Union[int, float, Decimal], short: bool = False) -> str:
    """
    Форматирование суммы в USD.
    
    Args:
        amount: Сумма в долларах
        short: Сокращённый формат (1.5M вместо 1,500,000)
        
    Returns:
        Отформатированная строка
        
    Example:
        >>> format_usd(1500000)
        '$1,500,000'
        >>> format_usd(1500000, short=True)
        '$1.5M'
    """
    amount = float(amount)
    
    if short:
        if amount >= 1_000_000_000:
            return f"${amount / 1_000_000_000:.1f}B"
        elif amount >= 1_000_000:
            return f"${amount / 1_000_000:.1f}M"
        elif amount >= 1_000:
            return f"${amount / 1_000:.1f}K"
        else:
            return f"${amount:,.0f}"
    else:
        return f"${amount:,.0f}"


def format_crypto(amount: Union[int, float, Decimal], symbol: str = "ETH", decimals: int = 4) -> str:
    """
    Форматирование криптовалютной суммы.
    
    Args:
        amount: Количество токенов
        symbol: Символ токена
        decimals: Знаков после запятой
        
    Returns:
        Отформатированная строка
        
    Example:
        >>> format_crypto(1250.5, "ETH")
        '1,250.5000 ETH'
    """
    amount = float(amount)
    
    if amount >= 1_000_000:
        return f"{amount:,.0f} {symbol}"
    elif amount >= 1:
        return f"{amount:,.{decimals}f} {symbol}"
    else:
        return f"{amount:.{decimals + 4}f} {symbol}"


def format_time_ago(timestamp: Union[int, float, datetime]) -> str:
    """
    Форматирование времени в стиле "X минут назад".
    
    Args:
        timestamp: Unix timestamp или datetime
        
    Returns:
        Строка вида "2 мин назад"
        
    Example:
        >>> format_time_ago(time.time() - 120)
        '2 мин назад'
    """
    if isinstance(timestamp, datetime):
        dt = timestamp
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.fromtimestamp(float(timestamp), tz=timezone.utc)
    
    now = datetime.now(timezone.utc)
    diff = now - dt
    seconds = int(diff.total_seconds())
    
    if seconds < 0:
        return "только что"
    elif seconds < 60:
        return f"{seconds} сек назад"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} мин назад"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours} ч назад"
    else:
        days = seconds // 86400
        return f"{days} дн назад"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Форматирование процентов.
    
    Args:
        value: Значение (0.15 = 15%)
        decimals: Знаков после запятой
        
    Returns:
        Строка с процентами
        
    Example:
        >>> format_percentage(0.156)
        '+15.60%'
    """
    percentage = value * 100
    sign = "+" if percentage > 0 else ""
    return f"{sign}{percentage:.{decimals}f}%"


def format_number(value: Union[int, float], short: bool = False) -> str:
    """
    Общее форматирование чисел.
    
    Args:
        value: Число
        short: Сокращённый формат
        
    Returns:
        Отформатированная строка
    """
    value = float(value)
    
    if short:
        if abs(value) >= 1_000_000_000:
            return f"{value / 1_000_000_000:.1f}B"
        elif abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.1f}M"
        elif abs(value) >= 1_000:
            return f"{value / 1_000:.1f}K"
    
    return f"{value:,.0f}"


def wei_to_eth(wei: int) -> Decimal:
    """
    Конвертация Wei в ETH.
    
    Args:
        wei: Сумма в Wei
        
    Returns:
        Сумма в ETH
    """
    return Decimal(wei) / Decimal(10 ** 18)


def eth_to_wei(eth: Union[int, float, Decimal]) -> int:
    """
    Конвертация ETH в Wei.
    
    Args:
        eth: Сумма в ETH
        
    Returns:
        Сумма в Wei
    """
    return int(Decimal(str(eth)) * Decimal(10 ** 18))


def is_valid_eth_address(address: str) -> bool:
    """
    Проверка валидности Ethereum адреса.
    
    Args:
        address: Адрес для проверки
        
    Returns:
        True если адрес валиден
    """
    if not address:
        return False
    if not address.startswith("0x"):
        return False
    if len(address) != 42:
        return False
    try:
        int(address, 16)
        return True
    except ValueError:
        return False


def truncate_hash(tx_hash: str, chars: int = 8) -> str:
    """
    Сокращение хеша транзакции.
    
    Args:
        tx_hash: Полный хеш
        chars: Символов с каждой стороны
        
    Returns:
        Сокращённый хеш
    """
    if not tx_hash or len(tx_hash) < chars * 2 + 4:
        return tx_hash
    return f"{tx_hash[:chars + 2]}...{tx_hash[-chars:]}"
