"""
bot.validators
~~~~~~~~~~~~~~
Per-field input validation for every CLI argument.

Each function is deliberately narrow — it validates exactly one field and
raises ``ValidationError`` with an actionable message on failure.
``validate_all()`` composes them into a single call and returns a clean,
type-safe parameter dictionary ready for the order layer.

Supported order types
---------------------
MARKET      — quantity only
LIMIT       — quantity + price (required)
STOP_MARKET — quantity + stop_price (required)
"""

from typing import Dict, Optional, Union

from bot.exceptions import ValidationError

# ── Allowed values ─────────────────────────────────────────────────────────────
_VALID_SIDES: frozenset = frozenset({"BUY", "SELL"})
_VALID_ORDER_TYPES: frozenset = frozenset({"MARKET", "LIMIT", "STOP_MARKET"})


# ── Individual field validators ───────────────────────────────────────────────

def validate_symbol(symbol: str) -> str:
    """
    Validate the trading-pair symbol.

    Rules
    -----
    - Must be non-empty after stripping whitespace
    - Must end with ``USDT`` (case-insensitive input; normalised to uppercase)

    Parameters
    ----------
    symbol:
        Raw symbol string from the CLI (e.g., ``btcusdt``, ``ETHUSDT``).

    Returns
    -------
    str
        Upper-cased, stripped symbol (e.g., ``BTCUSDT``).

    Raises
    ------
    ValidationError
        If the symbol is empty or does not end with ``USDT``.
    """
    sym = symbol.strip().upper()
    if not sym:
        raise ValidationError("Symbol cannot be empty.")
    if not sym.endswith("USDT"):
        raise ValidationError(
            f"Invalid symbol '{sym}'. "
            "Symbol must end with 'USDT' (e.g., BTCUSDT, ETHUSDT, SOLUSDT)."
        )
    return sym


def validate_side(side: str) -> str:
    """
    Validate the order side.

    Parameters
    ----------
    side:
        Raw side string from the CLI.

    Returns
    -------
    str
        Normalised side string: ``'BUY'`` or ``'SELL'``.

    Raises
    ------
    ValidationError
        If side is not ``BUY`` or ``SELL``.
    """
    s = side.strip().upper()
    if s not in _VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{s}'. "
            f"Accepted values: {', '.join(sorted(_VALID_SIDES))}."
        )
    return s


def validate_order_type(order_type: str) -> str:
    """
    Validate the order type.

    Parameters
    ----------
    order_type:
        Raw order-type string from the CLI.

    Returns
    -------
    str
        Normalised order type: ``'MARKET'``, ``'LIMIT'``, or ``'STOP_MARKET'``.

    Raises
    ------
    ValidationError
        If the type is not one of the accepted values.
    """
    ot = order_type.strip().upper()
    if ot not in _VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{ot}'. "
            f"Accepted values: {', '.join(sorted(_VALID_ORDER_TYPES))}."
        )
    return ot


def validate_quantity(quantity: str) -> float:
    """
    Validate order quantity.

    Parameters
    ----------
    quantity:
        Raw quantity string from the CLI (e.g., ``'0.001'``).

    Returns
    -------
    float
        Parsed positive quantity.

    Raises
    ------
    ValidationError
        If the value is non-numeric or not greater than zero.
    """
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(
            f"Invalid quantity '{quantity}'. "
            "Must be a positive numeric value (e.g., 0.001, 1.5)."
        )
    if qty <= 0:
        raise ValidationError(
            f"Invalid quantity '{qty}'. Quantity must be greater than zero."
        )
    return qty


def validate_price(
    price: Optional[str],
    order_type: str,
) -> Optional[float]:
    """
    Validate the limit price.

    Rules
    -----
    - ``LIMIT``       : price is required and must be a positive number.
    - ``MARKET``      : price is not used; ``None`` is returned silently.
    - ``STOP_MARKET`` : price is not used; ``None`` is returned silently.

    Parameters
    ----------
    price:
        Raw price string from the CLI, or ``None`` if not supplied.
    order_type:
        Already-normalised order type string.

    Returns
    -------
    float | None
        Parsed positive float for LIMIT orders; ``None`` otherwise.

    Raises
    ------
    ValidationError
        If order type is LIMIT and price is missing or invalid.
    """
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError(
                "Price is required for LIMIT orders. Use --price <value>."
            )
        try:
            p = float(price)
        except (ValueError, TypeError):
            raise ValidationError(
                f"Invalid price '{price}'. "
                "Must be a positive numeric value (e.g., 50000, 29999.99)."
            )
        if p <= 0:
            raise ValidationError(
                f"Invalid price '{p}'. Price must be greater than zero."
            )
        return p
    return None


def validate_stop_price(
    stop_price: Optional[str],
    order_type: str,
) -> Optional[float]:
    """
    Validate the stop trigger price.

    Rules
    -----
    - ``STOP_MARKET`` : stop_price is required and must be a positive number.
    - All others      : stop_price is ignored; ``None`` is returned silently.

    Parameters
    ----------
    stop_price:
        Raw stop-price string from the CLI, or ``None`` if not supplied.
    order_type:
        Already-normalised order type string.

    Returns
    -------
    float | None
        Parsed positive float for STOP_MARKET orders; ``None`` otherwise.

    Raises
    ------
    ValidationError
        If order type is STOP_MARKET and stop_price is missing or invalid.
    """
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValidationError(
                "Stop price is required for STOP_MARKET orders. "
                "Use --stop-price <value>."
            )
        try:
            sp = float(stop_price)
        except (ValueError, TypeError):
            raise ValidationError(
                f"Invalid stop price '{stop_price}'. "
                "Must be a positive numeric value (e.g., 40000)."
            )
        if sp <= 0:
            raise ValidationError(
                f"Invalid stop price '{sp}'. Stop price must be greater than zero."
            )
        return sp
    return None


# ── Composite validator ────────────────────────────────────────────────────────

def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> Dict[str, Union[str, float, None]]:
    """
    Run every field validator and return a sanitised parameter dictionary.

    Parameters
    ----------
    symbol      : Trading-pair symbol string from the CLI.
    side        : Order side string from the CLI.
    order_type  : Order type string from the CLI.
    quantity    : Quantity string from the CLI.
    price       : Limit price string (optional; required if type is LIMIT).
    stop_price  : Stop trigger price string (optional; required if STOP_MARKET).

    Returns
    -------
    dict
        Keys: ``symbol``, ``side``, ``order_type``, ``quantity``,
        ``price``, ``stop_price``.

    Raises
    ------
    ValidationError
        On the first failing check.

    Examples
    --------
    >>> params = validate_all("BTCUSDT", "BUY", "LIMIT", "0.001", price="50000")
    >>> params["price"]
    50000.0
    """
    # Normalise order_type first — subsequent validators depend on it
    validated_order_type = validate_order_type(order_type)

    return {
        "symbol":     validate_symbol(symbol),
        "side":       validate_side(side),
        "order_type": validated_order_type,
        "quantity":   validate_quantity(quantity),
        "price":      validate_price(price, validated_order_type),
        "stop_price": validate_stop_price(stop_price, validated_order_type),
    }
