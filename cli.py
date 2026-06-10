#!/usr/bin/env python3
"""
cli.py
~~~~~~
Binance Futures Testnet — Trading Bot CLI Entry Point.

Orchestrates the full order lifecycle:
    1. Parse and validate CLI arguments
    2. Display a colour-coded order request summary
    3. Initialise the Binance Futures Testnet client
    4. Place the order via the orders layer
    5. Display a colour-coded response detail table
    6. Print a clear success / failure banner

Usage
-----
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
  python cli.py --symbol BTCUSDT --side BUY  --type LIMIT      --quantity 0.001 --price 50000
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 40000

Run ``python cli.py --help`` for the full argument reference.
"""

import argparse
import sys
from typing import Dict, Optional, Union

import colorama
from colorama import Fore, Style

from bot.logging_config import setup_logging, get_logger
from bot.validators import validate_all
from bot.client import create_client
from bot.orders import place_order
from bot.exceptions import (
    ValidationError,
    OrderError,
    ClientInitializationError,
)

# Initialise colorama — auto-reset after every print so colours never bleed
colorama.init(autoreset=True)

# ── Layout constants ──────────────────────────────────────────────────────────
_W: int = 64          # banner / divider width
_KW: int = 24         # key column width in detail tables


# ─────────────────────────── terminal helpers ─────────────────────────────────

def _div(char: str = "─") -> str:
    """Return a full-width divider string."""
    return char * _W


def print_app_header() -> None:
    """Print the application title banner."""
    print(f"\n{Fore.CYAN}{_div('═')}")
    print(f"  🤖  Binance Futures Testnet  ·  Trading Bot CLI")
    print(f"  Targeting: https://testnet.binancefuture.com")
    print(f"{_div('═')}{Style.RESET_ALL}")


def print_section(title: str) -> None:
    """Print a section header divider with a title."""
    print(f"\n{Fore.CYAN}{_div()}")
    print(f"  {title}")
    print(f"{_div()}{Style.RESET_ALL}")


def print_kv(key: str, value: str, value_color: str = Fore.WHITE) -> None:
    """Print a two-column key-value row."""
    print(
        f"  {Fore.YELLOW}{key:<{_KW}}{Style.RESET_ALL}"
        f"  {value_color}{value}{Style.RESET_ALL}"
    )


def print_success(message: str) -> None:
    """Print a green success banner."""
    print(f"\n{Fore.GREEN}{_div()}")
    print(f"  ✔  {message}")
    print(f"{_div()}{Style.RESET_ALL}\n")


def print_failure(message: str) -> None:
    """Print a red failure banner."""
    print(f"\n{Fore.RED}{_div()}")
    print(f"  ✘  {message}")
    print(f"{_div()}{Style.RESET_ALL}\n")


def print_inline_error(label: str, detail: str) -> None:
    """Print a single-line inline error before the failure banner."""
    print(f"\n  {Fore.RED}⚠  {label}:{Style.RESET_ALL} {detail}")


# ─────────────────────────── argument parser ─────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """
    Construct and return the CLI argument parser.

    Returns
    -------
    argparse.ArgumentParser
        Fully configured parser with all supported arguments.
    """
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance Futures Testnet — CLI Trading Bot\n"
            "Place MARKET, LIMIT, and STOP_MARKET orders on USDT-M Futures Testnet."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "────────────────────────────────────────────────────\n"
            "Examples\n"
            "────────────────────────────────────────────────────\n"
            "  Market buy\n"
            "    python cli.py --symbol BTCUSDT --side BUY \\\n"
            "                  --type MARKET --quantity 0.001\n\n"
            "  Limit sell\n"
            "    python cli.py --symbol BTCUSDT --side SELL \\\n"
            "                  --type LIMIT --quantity 0.001 --price 90000\n\n"
            "  Stop-market sell (stop-loss)\n"
            "    python cli.py --symbol BTCUSDT --side SELL \\\n"
            "                  --type STOP_MARKET --quantity 0.001 --stop-price 40000\n"
            "────────────────────────────────────────────────────"
        ),
    )

    parser.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair — must end in USDT (e.g., BTCUSDT, ETHUSDT)",
    )
    parser.add_argument(
        "--side",
        required=True,
        metavar="SIDE",
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        required=True,
        dest="order_type",
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity in base-asset units (e.g., 0.001)",
    )
    parser.add_argument(
        "--price",
        required=False,
        default=None,
        metavar="PRICE",
        help="Limit price in USDT — required for LIMIT orders",
    )
    parser.add_argument(
        "--stop-price",
        required=False,
        default=None,
        dest="stop_price",
        metavar="STOP_PRICE",
        help="Trigger price in USDT — required for STOP_MARKET orders",
    )
    parser.add_argument(
        "--log-level",
        required=False,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        metavar="LEVEL",
        help="Logging verbosity: DEBUG | INFO | WARNING | ERROR  (default: INFO)",
    )

    return parser


# ─────────────────────── output rendering ─────────────────────────────────────

def render_request_summary(
    params: Dict[str, Union[str, float, None]]
) -> None:
    """
    Print a colour-coded order request summary table.

    Parameters
    ----------
    params:
        Sanitised parameter dict returned by ``validate_all()``.
    """
    side_color = Fore.GREEN if params["side"] == "BUY" else Fore.RED

    print_section("ORDER REQUEST SUMMARY")
    print_kv("Symbol",     str(params["symbol"]))
    print_kv("Side",       str(params["side"]),       side_color)
    print_kv("Order Type", str(params["order_type"]))
    print_kv("Quantity",   str(params["quantity"]))

    if params.get("price") is not None:
        print_kv("Limit Price",  f'{params["price"]:,.2f} USDT')
    else:
        print_kv("Limit Price",  "—  (not applicable)", Fore.YELLOW)

    if params.get("stop_price") is not None:
        print_kv("Stop Price",   f'{params["stop_price"]:,.2f} USDT', Fore.YELLOW)
    else:
        print_kv("Stop Price",   "—  (not applicable)", Fore.YELLOW)


def render_response_details(response: Dict) -> None:
    """
    Print a colour-coded order response detail table.

    Parameters
    ----------
    response:
        Raw Binance API response dictionary.
    """
    status: str = str(response.get("status", "—"))
    side: str = str(response.get("side", "—"))

    status_color = (
        Fore.GREEN  if status == "FILLED" else
        Fore.CYAN   if status == "NEW"    else
        Fore.YELLOW
    )
    side_color = Fore.GREEN if side == "BUY" else Fore.RED

    # Format avg price
    raw_avg = response.get("avgPrice", "0") or "0"
    try:
        avg_val = float(raw_avg)
        avg_display = (
            f"{avg_val:,.2f} USDT" if avg_val > 0
            else "Pending — order not yet filled"
        )
    except (ValueError, TypeError):
        avg_display = str(raw_avg)

    # Format stop price (only relevant for STOP_MARKET)
    raw_stop = response.get("stopPrice", "0") or "0"
    try:
        stop_val = float(raw_stop)
        stop_display = (
            f"{stop_val:,.2f} USDT" if stop_val > 0 else "—"
        )
        stop_color = Fore.YELLOW if stop_val > 0 else Fore.WHITE
    except (ValueError, TypeError):
        stop_display = str(raw_stop)
        stop_color = Fore.WHITE

    print_section("ORDER RESPONSE DETAILS")
    print_kv("Order ID",        str(response.get("orderId",       "—")))
    print_kv("Client Order ID", str(response.get("clientOrderId", "—")))
    print_kv("Symbol",          str(response.get("symbol",        "—")))
    print_kv("Side",            side,                              side_color)
    print_kv("Type",            str(response.get("type",          "—")))
    print_kv("Status",          status,                            status_color)
    print_kv("Orig Qty",        str(response.get("origQty",       "—")))
    print_kv("Executed Qty",    str(response.get("executedQty",   "—")))
    print_kv("Avg Price",       avg_display)
    print_kv("Stop Price",      stop_display,                      stop_color)
    print_kv("Time In Force",   str(response.get("timeInForce",   "—")))
    print_kv("Update Time",     str(response.get("updateTime",    "—")))


# ─────────────────────────────── main ────────────────────────────────────────

def main() -> None:
    """
    CLI entry point.

    Exit codes
    ----------
    0 — Order placed successfully.
    1 — Validation error, client initialisation error, or order failure.
    """
    parser = build_parser()
    args = parser.parse_args()

    # Initialise logging as early as possible so every event is captured
    setup_logging(log_level=args.log_level)
    logger = get_logger(__name__)

    print_app_header()

    logger.info(
        "CLI invoked | symbol=%s side=%s type=%s quantity=%s "
        "price=%s stop_price=%s log_level=%s",
        args.symbol, args.side, args.order_type, args.quantity,
        args.price, args.stop_price, args.log_level,
    )

    # ── Step 1: Validate all inputs ───────────────────────────────────────────
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        print_inline_error("Validation Error", str(exc))
        print_failure("Order rejected — please correct the input and try again.")
        sys.exit(1)

    render_request_summary(params)

    # ── Step 2: Initialise the Binance client ─────────────────────────────────
    try:
        client = create_client()
    except ClientInitializationError as exc:
        logger.error("Client init failed: %s", exc)
        print_inline_error("Configuration Error", str(exc))
        print_failure(
            "Could not connect to Binance Testnet — verify your .env credentials."
        )
        sys.exit(1)

    # ── Step 3: Place the order ───────────────────────────────────────────────
    try:
        response = place_order(
            client=client,
            symbol=str(params["symbol"]),
            side=str(params["side"]),
            order_type=str(params["order_type"]),
            quantity=float(params["quantity"]),        # type: ignore[arg-type]
            price=params.get("price"),                 # type: ignore[arg-type]
            stop_price=params.get("stop_price"),       # type: ignore[arg-type]
        )
    except OrderError as exc:
        logger.error("Order placement failed: %s", exc)
        print_inline_error("Order Error", str(exc))
        print_failure(
            "Order placement failed — check logs/trading_bot.log for details."
        )
        sys.exit(1)

    # ── Step 4: Render result ─────────────────────────────────────────────────
    render_response_details(response)
    print_success(
        f"{params['order_type']} {params['side']} order for "
        f"{params['quantity']} {params['symbol']} placed successfully!"
    )

    logger.info(
        "CLI completed successfully | symbol=%s order_type=%s side=%s",
        params["symbol"], params["order_type"], params["side"],
    )


if __name__ == "__main__":
    main()
