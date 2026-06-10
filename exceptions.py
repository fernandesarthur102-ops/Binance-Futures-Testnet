"""
bot.exceptions
~~~~~~~~~~~~~~
Custom exception hierarchy for the trading bot.

All application exceptions descend from ``TradingBotError`` so callers
can catch the entire family with a single clause when needed.

Hierarchy
---------
TradingBotError
    ValidationError           -- bad / missing CLI input
    OrderError                -- Binance API or network failure
    ClientInitializationError -- credentials missing or client setup failure
"""


class TradingBotError(Exception):
    """Base class for every trading-bot-specific error."""


class ValidationError(TradingBotError):
    """
    Raised when a user-supplied CLI argument fails validation.

    Examples
    --------
    - Symbol does not end with ``USDT``
    - Side is not ``BUY`` or ``SELL``
    - Quantity is zero or negative
    - Price omitted for a LIMIT order
    """


class OrderError(TradingBotError):
    """
    Raised when an order placement attempt fails.

    Wraps lower-level exceptions (BinanceAPIException, Timeout, etc.)
    so the CLI layer only needs to handle one exception type.
    """


class ClientInitializationError(TradingBotError):
    """
    Raised when the Binance client cannot be constructed.

    Typical causes:
    - ``BINANCE_API_KEY`` or ``BINANCE_API_SECRET`` absent from ``.env``
    - Network unavailable at startup
    """
