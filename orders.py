"""
bot.orders
~~~~~~~~~~
Order placement layer for Binance Futures Testnet.

Public surface
--------------
place_order()
    Top-level dispatcher — routes to the correct handler based on order_type.

Internal handlers
-----------------
place_market_order()     — MARKET execution
place_limit_order()      — LIMIT with GTC time-in-force
place_stop_market_order()— STOP_MARKET triggered at a configurable stop price

Error handling
--------------
All Binance API and network exceptions are caught in ``_handle_api_error()``,
logged with full context, and re-raised as ``OrderError`` so the CLI layer
only needs to handle one exception type.
"""

import json
from typing import Any, Dict, NoReturn, Optional

import requests
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.exceptions import OrderError
from bot.logging_config import get_logger

logger = get_logger(__name__)


# ── Private helpers ───────────────────────────────────────────────────────────

def _log_request(params: Dict[str, Any]) -> None:
    """Serialise and log outgoing order parameters at INFO level."""
    logger.info("Order request:  %s", json.dumps(params, default=str))


def _log_response(response: Dict[str, Any]) -> None:
    """Serialise and log the raw Binance API response at INFO level."""
    logger.info("Order response: %s", json.dumps(response, default=str))


def _handle_api_error(exc: Exception, label: str) -> NoReturn:
    """
    Log a placement failure and raise ``OrderError``.

    Handles the following exception types explicitly:
    - ``BinanceAPIException``         — API-level rejection (code + message)
    - ``BinanceRequestException``     — malformed request
    - ``requests.exceptions.Timeout`` — network timeout
    - ``requests.exceptions.ConnectionError`` — no route to host
    - All others                       — unexpected / generic errors

    Parameters
    ----------
    exc:
        The caught exception to wrap.
    label:
        Short description used in log messages (e.g., ``'MARKET BUY'``).

    Raises
    ------
    OrderError
        Always — this function never returns normally.
    """
    if isinstance(exc, BinanceAPIException):
        logger.error(
            "%s order failed — BinanceAPIException: code=%s msg=%s",
            label, exc.code, exc.message,
        )
        raise OrderError(
            f"Binance API error [{exc.code}]: {exc.message}"
        ) from exc

    if isinstance(exc, BinanceRequestException):
        logger.error(
            "%s order failed — BinanceRequestException: %s", label, exc
        )
        raise OrderError(f"Binance request error: {exc}") from exc

    if isinstance(exc, requests.exceptions.Timeout):
        logger.error("%s order failed — request timed out", label)
        raise OrderError(
            "Request timed out. Check your internet connection and try again."
        ) from exc

    if isinstance(exc, requests.exceptions.ConnectionError):
        logger.error("%s order failed — connection error: %s", label, exc)
        raise OrderError(
            "Connection failed. Check your internet connection and try again."
        ) from exc

    # Catch-all for truly unexpected failures
    logger.error(
        "%s order failed — unexpected error: %s", label, exc, exc_info=True
    )
    raise OrderError(f"Unexpected error during order placement: {exc}") from exc


# ── Order handlers ────────────────────────────────────────────────────────────

def place_market_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
) -> Dict[str, Any]:
    """
    Place a MARKET order on Binance Futures Testnet.

    A MARKET order executes immediately at the best available price.
    No price argument is accepted; execution price is determined by the
    order book at the moment the order reaches the matching engine.

    Parameters
    ----------
    client   : Authenticated Binance Futures Testnet client.
    symbol   : Trading pair (e.g., ``BTCUSDT``).
    side     : ``'BUY'`` or ``'SELL'``.
    quantity : Order size in base-asset units.

    Returns
    -------
    dict
        Raw Binance API response containing ``orderId``, ``status``,
        ``executedQty``, ``avgPrice``, and related fields.

    Raises
    ------
    OrderError
        On any Binance API, network, or unexpected error.
    """
    label = f"MARKET {side}"
    _log_request(
        {"symbol": symbol, "side": side, "type": "MARKET", "quantity": quantity}
    )

    try:
        response: Dict[str, Any] = client.futures_create_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity,
        )
        _log_response(response)
        logger.info(
            "%s placed successfully | orderId=%s | status=%s",
            label, response.get("orderId"), response.get("status"),
        )
        return response

    except Exception as exc:
        _handle_api_error(exc, label)


def place_limit_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
) -> Dict[str, Any]:
    """
    Place a LIMIT order on Binance Futures Testnet.

    A LIMIT order rests in the order book until the market price reaches
    the specified limit price.  Orders are placed with
    ``timeInForce=GTC`` (Good Till Cancelled).

    Parameters
    ----------
    client   : Authenticated Binance Futures Testnet client.
    symbol   : Trading pair (e.g., ``BTCUSDT``).
    side     : ``'BUY'`` or ``'SELL'``.
    quantity : Order size in base-asset units.
    price    : Limit price in USDT.

    Returns
    -------
    dict
        Raw Binance API response.  ``status`` will typically be ``'NEW'``
        for an unfilled resting order.

    Raises
    ------
    OrderError
        On any Binance API, network, or unexpected error.
    """
    label = f"LIMIT {side}"
    _log_request(
        {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": "GTC",
        }
    )

    try:
        response: Dict[str, Any] = client.futures_create_order(
            symbol=symbol,
            side=side,
            type="LIMIT",
            quantity=quantity,
            price=price,
            timeInForce="GTC",
        )
        _log_response(response)
        logger.info(
            "%s placed successfully | orderId=%s | status=%s | price=%s",
            label, response.get("orderId"), response.get("status"), price,
        )
        return response

    except Exception as exc:
        _handle_api_error(exc, label)


def place_stop_market_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> Dict[str, Any]:
    """
    Place a STOP_MARKET order on Binance Futures Testnet.

    A STOP_MARKET order triggers a market execution once the mark price (or
    contract price, depending on ``workingType``) crosses ``stop_price``.
    This is commonly used as a stop-loss.

    Parameters
    ----------
    client     : Authenticated Binance Futures Testnet client.
    symbol     : Trading pair (e.g., ``BTCUSDT``).
    side       : ``'BUY'`` or ``'SELL'``.
    quantity   : Order size in base-asset units.
    stop_price : Trigger price in USDT.

    Returns
    -------
    dict
        Raw Binance API response.  ``status`` will typically be ``'NEW'``
        for a pending trigger order.

    Raises
    ------
    OrderError
        On any Binance API, network, or unexpected error.
    """
    label = f"STOP_MARKET {side}"
    _log_request(
        {
            "symbol": symbol,
            "side": side,
            "type": "STOP_MARKET",
            "quantity": quantity,
            "stopPrice": stop_price,
        }
    )

    try:
        response: Dict[str, Any] = client.futures_create_order(
            symbol=symbol,
            side=side,
            type="STOP_MARKET",
            quantity=quantity,
            stopPrice=stop_price,
        )
        _log_response(response)
        logger.info(
            "%s placed successfully | orderId=%s | status=%s | stopPrice=%s",
            label, response.get("orderId"), response.get("status"), stop_price,
        )
        return response

    except Exception as exc:
        _handle_api_error(exc, label)


# ── Public dispatcher ─────────────────────────────────────────────────────────

def place_order(
    client: Client,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Route an order to the appropriate placement handler.

    This is the **only** function the CLI layer should call.  It decouples
    the CLI from specific handler signatures and makes adding new order
    types a one-line change here.

    Parameters
    ----------
    client     : Authenticated Binance Futures Testnet client.
    symbol     : Trading pair (e.g., ``BTCUSDT``).
    side       : ``'BUY'`` or ``'SELL'``.
    order_type : ``'MARKET'``, ``'LIMIT'``, or ``'STOP_MARKET'``.
    quantity   : Order size in base-asset units.
    price      : Limit price — required when ``order_type='LIMIT'``.
    stop_price : Trigger price — required when ``order_type='STOP_MARKET'``.

    Returns
    -------
    dict
        Raw Binance API response from the matched handler.

    Raises
    ------
    OrderError
        On unsupported order type or any placement failure.
    """
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)

    if order_type == "LIMIT":
        return place_limit_order(client, symbol, side, quantity, price)

    if order_type == "STOP_MARKET":
        return place_stop_market_order(client, symbol, side, quantity, stop_price)

    # This branch is unreachable if validate_all() ran first,
    # but is retained as a defensive programming measure.
    raise OrderError(
        f"Unsupported order type: '{order_type}'. "
        "Accepted values: MARKET, LIMIT, STOP_MARKET."
    )
