# 🤖 Binance Futures Testnet — Trading Bot

A **production-grade CLI trading bot** written in Python that places `MARKET`,
`LIMIT`, and `STOP_MARKET` orders on the Binance Futures USDT-M Testnet.

Built with layered clean architecture, structured rotating logs, a typed custom
exception hierarchy, and colour-coded terminal output.

---

## 📋 Table of Contents

1. [Project Overview](#-project-overview)
2. [Features](#-features)
3. [Architecture](#-architecture)
4. [Installation](#-installation)
5. [Setup Binance Futures Testnet](#-setup-binance-futures-testnet)
6. [Configure Environment](#-configure-environment)
7. [Running Examples](#-running-examples)
8. [CLI Reference](#-cli-reference)
9. [Logging Explanation](#-logging-explanation)
10. [Error Handling Explanation](#-error-handling-explanation)
11. [Assumptions](#-assumptions)
12. [Future Improvements](#-future-improvements)

---

## 📌 Project Overview

This bot connects **exclusively** to the Binance Futures Testnet
(`https://testnet.binancefuture.com`) — no real funds are involved.

The application accepts order parameters via CLI arguments, validates every
field before touching the network, and dispatches the order through a
dedicated API layer. Every request, response, validation failure, and error
is written to a rotating log file for full traceability.

---

## ✨ Features

| Feature | Detail |
|---------|--------|
| **Order types** | `MARKET`, `LIMIT`, `STOP_MARKET` (stop-loss) |
| **Sides** | `BUY`, `SELL` |
| **Input validation** | Per-field rules with precise, actionable error messages |
| **Colourised CLI** | Green/red success-failure banners, colour-coded field values |
| **Rotating log file** | 5 MB per file · 3 backups · ISO 8601 timestamps |
| **Custom exceptions** | Typed hierarchy: `ValidationError`, `OrderError`, `ClientInitializationError` |
| **Credential security** | Loaded from `.env` via `python-dotenv`; never hard-coded |
| **Testnet-safe** | Targets testnet only; will never touch production funds |
| **Bonus: STOP_MARKET** | Third order type for stop-loss scenarios |
| **Bonus: Enhanced UX** | `colorama`-powered banners, key-value tables, inline error hints |

---

## 🏗️ Architecture

```
trading_bot/
│
├── bot/
│   ├── __init__.py          # Package: exports public API surface
│   ├── client.py            # Binance client factory — loads .env, sets testnet URL
│   ├── orders.py            # Order placement — MARKET, LIMIT, STOP_MARKET handlers
│   ├── validators.py        # Per-field validation — raises ValidationError on failure
│   ├── logging_config.py    # Rotating file handler + get_logger() helper
│   └── exceptions.py        # Custom exception hierarchy
│
├── logs/
│   ├── trading_bot.log      # Auto-created on first run (see sample below)
│   └── .gitkeep             # Ensures the directory is tracked by git
│
├── cli.py                   # Argparse entry point + colorama output
├── .env.example             # Credentials template
├── requirements.txt
├── README.md
└── .gitignore
```

### Layer Responsibilities

| Layer | File | Responsibility |
|-------|------|----------------|
| **CLI** | `cli.py` | Parse args, render output, orchestrate the full lifecycle |
| **Validation** | `validators.py` | Sanitise & validate every input field; raise `ValidationError` |
| **Client** | `client.py` | Build the Binance client; inject testnet URL; wrap credential errors |
| **Orders** | `orders.py` | Call Binance API; log request/response; raise `OrderError` on failure |
| **Exceptions** | `exceptions.py` | Typed exception hierarchy — one root, three leaf types |
| **Logging** | `logging_config.py` | Rotating file handler; idempotent `setup_logging()`; `get_logger()` |

### Data Flow

```
CLI args
   │
   ▼
validate_all()          ← raises ValidationError on bad input
   │
   ▼
create_client()         ← raises ClientInitializationError on bad credentials
   │
   ▼
place_order()           ← dispatches to place_market / place_limit / place_stop_market
   │                        raises OrderError on API / network failure
   ▼
render_response_details()
   │
   ▼
print_success() / print_failure()
```

---

## 🚀 Installation

**Prerequisites:** Python 3.8 or newer, `pip`.

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/trading_bot.git
cd trading_bot

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate.bat       # Windows CMD
venv\Scripts\Activate.ps1       # Windows PowerShell

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🔑 Setup Binance Futures Testnet

### Step 1 — Create an Account

1. Visit **<https://testnet.binancefuture.com>**
2. Click **"Get Started"** and authenticate with your GitHub account
3. Testnet USDT balance is automatically provisioned — no deposit required

### Step 2 — Generate API Keys

1. Once logged in, click your **avatar** (top-right corner) → **"API Key"**
2. Click **"Generate"**
3. Copy both the **API Key** and the **Secret Key**

> ⚠️ The Secret Key is **only shown once**. Store it immediately in your `.env` file.
>
> ⚠️ These keys are **testnet-only** — they will not work on the live exchange.

---

## ⚙️ Configure Environment

```bash
cp .env.example .env
```

Open `.env` and paste your testnet credentials:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

The `.env` file is listed in `.gitignore` — it will **never** be committed
to version control.

---

## ▶️ Running Examples

### Market Buy

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market Sell

```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Limit Buy

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 50000
```

### Limit Sell

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

### Stop-Market Sell *(triggers a market sell when price drops to 40 000)*

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 40000
```

### ETHUSDT — verbose debug logging

```bash
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01 --log-level DEBUG
```

### Expected terminal output (MARKET BUY)

```
════════════════════════════════════════════════════════════════
  🤖  Binance Futures Testnet  ·  Trading Bot CLI
  Targeting: https://testnet.binancefuture.com
════════════════════════════════════════════════════════════════

────────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────────
  Symbol                    BTCUSDT
  Side                      BUY
  Order Type                MARKET
  Quantity                  0.001
  Limit Price               —  (not applicable)
  Stop Price                —  (not applicable)

────────────────────────────────────────────────────────────────
  ORDER RESPONSE DETAILS
────────────────────────────────────────────────────────────────
  Order ID                  3784920148
  Client Order ID           x-Cb7ytekUp3a1b2c3d4e5f6a7
  Symbol                    BTCUSDT
  Side                      BUY
  Type                      MARKET
  Status                    FILLED
  Orig Qty                  0.001
  Executed Qty              0.001
  Avg Price                 42,318.50 USDT
  Stop Price                —
  Time In Force             GTC
  Update Time               1705311821547

────────────────────────────────────────────────────────────────
  ✔  MARKET BUY order for 0.001 BTCUSDT placed successfully!
────────────────────────────────────────────────────────────────
```

---

## 📖 CLI Reference

| Argument | Required | Description |
|----------|:--------:|-------------|
| `--symbol` | ✅ | Trading pair — must end in `USDT` (e.g., `BTCUSDT`, `ETHUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✅ | Positive quantity in base-asset units (e.g., `0.001`) |
| `--price` | ⚠️ | Limit price in USDT — **required for `LIMIT` orders** |
| `--stop-price` | ⚠️ | Trigger price in USDT — **required for `STOP_MARKET` orders** |
| `--log-level` | ❌ | `DEBUG` / `INFO` / `WARNING` / `ERROR` — default `INFO` |

---

## 📝 Logging Explanation

Log files live in **`logs/trading_bot.log`** and rotate automatically.

| Setting | Value |
|---------|-------|
| Max file size | 5 MB |
| Backup count | 3 (`trading_bot.log.1`, `.2`, `.3`) |
| Format | `TIMESTAMP \| LEVEL \| MODULE \| MESSAGE` |
| Encoding | UTF-8 |

### What is logged and at which level

| Event | Level |
|-------|-------|
| Client initialisation success | `INFO` |
| Order request parameters | `INFO` |
| Full raw Binance API response | `INFO` |
| Successful order confirmation | `INFO` |
| CLI start / end markers | `INFO` |
| Validation failures | `WARNING` |
| Binance API errors (`code` + `message`) | `ERROR` |
| Network timeout / connection failure | `ERROR` |
| Client initialisation failure | `ERROR` |
| Unexpected exceptions (+ traceback) | `ERROR` |

### Design decisions

- **No console handler** — log output goes to file only; the terminal shows
  only the colour-coded user-facing summary. This keeps the CLI clean while
  preserving a full audit trail.
- **Idempotent `setup_logging()`** — safe to call multiple times; subsequent
  calls update the level without adding duplicate handlers.
- **Rotating handler** — prevents unbounded disk growth in long-running
  deployments. Three compressed backups are retained by default.

---

## 🛡️ Error Handling Explanation

Every error is surfaced in two places:

1. **Log file** — structured, machine-readable, with full context
2. **Terminal** — user-friendly inline hint + red failure banner

### Exception hierarchy

```
TradingBotError                     (base — catch-all for the whole app)
├── ValidationError                 (bad CLI input)
├── OrderError                      (Binance API / network failure)
└── ClientInitializationError       (missing credentials / startup failure)
```

### Error-to-handling matrix

| Scenario | Exception raised | CLI output |
|----------|-----------------|------------|
| Symbol doesn't end in `USDT` | `ValidationError` | ⚠️ inline error + red banner, exit 1 |
| Side not `BUY`/`SELL` | `ValidationError` | ⚠️ inline error + red banner, exit 1 |
| Non-numeric quantity | `ValidationError` | ⚠️ inline error + red banner, exit 1 |
| Missing `--price` on `LIMIT` | `ValidationError` | ⚠️ inline error + red banner, exit 1 |
| Missing `--stop-price` on `STOP_MARKET` | `ValidationError` | ⚠️ inline error + red banner, exit 1 |
| Missing API credentials | `ClientInitializationError` | ⚠️ inline error + red banner, exit 1 |
| Binance API rejection | `OrderError` (wraps `BinanceAPIException`) | ⚠️ inline error + red banner, exit 1 |
| Malformed API request | `OrderError` (wraps `BinanceRequestException`) | ⚠️ inline error + red banner, exit 1 |
| Network timeout | `OrderError` (wraps `requests.Timeout`) | ⚠️ inline error + red banner, exit 1 |
| Connection refused | `OrderError` (wraps `requests.ConnectionError`) | ⚠️ inline error + red banner, exit 1 |
| Any other exception | `OrderError` | ⚠️ inline error + red banner, exit 1 |

Exit code `0` — success. Exit code `1` — any failure.

---

## 📌 Assumptions

1. **USDT-M Futures Testnet only.** The bot explicitly targets
   `testnet.binancefuture.com`. It does not support Spot, Delivery (COIN-M),
   or the production exchange.

2. **LIMIT orders use GTC.** `timeInForce=GTC` (Good Till Cancelled) is
   applied to all LIMIT orders. This is the most common choice for algorithmic
   trading; other values (`IOC`, `FOK`, `GTX`) can be added as a future
   `--time-in-force` argument.

3. **Quantity precision is user-supplied.** Binance symbols have LOT_SIZE
   filters (e.g., BTCUSDT minimum quantity is `0.001`). The bot passes the
   user-supplied quantity directly to the API; Binance returns an error if the
   precision is wrong.

4. **Price is ignored for MARKET orders.** If `--price` is accidentally
   supplied with `--type MARKET`, the value is silently discarded.

5. **Single order per invocation.** Each CLI run places exactly one order.
   Batch, chained, or conditional orders are out of scope.

6. **python-binance >= 1.0.16 required.** The `testnet=True` constructor
   parameter sets `FUTURES_URL` to the testnet endpoint in this version. The
   factory also sets the URL explicitly as a safety net for older installs.

7. **Python 3.8+.** The codebase uses f-strings, `frozenset`, `typing.Dict`,
   `typing.NoReturn`, and `from __future__ import annotations`-compatible
   type hints.

---

## 🔮 Future Improvements

- [ ] **OCO orders** — one-cancels-the-other entry + stop-loss + take-profit
- [ ] **Interactive prompt mode** — step-by-step guided input via `prompt_toolkit`
- [ ] **Account dashboard** — show open positions, unrealised PnL, and
      available margin before order placement
- [ ] **Order status polling** — after placement, poll until `FILLED` and
      display the final average execution price
- [ ] **`--time-in-force` flag** — expose `GTC`, `IOC`, `FOK`, `GTX` for LIMIT
- [ ] **YAML config file** — store default symbol, leverage, and quantity
      preferences in `config.yaml`
- [ ] **Pytest suite** — unit tests with mocked Binance responses for every
      handler and all validation edge cases
- [ ] **Docker** — `Dockerfile` + `docker-compose.yml` for one-command deployment
- [ ] **WebSocket price feed** — live bid/ask display before order confirmation
- [ ] **TWAP execution** — split a large order into time-weighted slices

---

## 📄 License

MIT — free to use, modify, and distribute.
