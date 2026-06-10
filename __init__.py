"""
trading_bot.bot
~~~~~~~~~~~~~~~
Binance Futures Testnet (USDT-M) order placement package.

Exports the public surface used by the CLI layer:
    create_client  — authenticated Binance Futures Testnet client factory
    place_order    — order dispatcher (MARKET / LIMIT / STOP_MARKET)
    validate_all   — full input validation, returns sanitised param dict
    setup_logging  — rotating-file logger initialiser
    get_logger     — named-logger factory
"""

from bot.client import create_client
from bot.orders import place_order
from bot.validators import validate_all
from bot.logging_config import setup_logging, get_logger

__all__ = [
    "create_client",
    "place_order",
    "validate_all",
    "setup_logging",
    "get_logger",
]
