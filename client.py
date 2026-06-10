"""
bot.client
~~~~~~~~~~
Binance client factory for the Futures USDT-M Testnet.

Responsibilities
----------------
1. Load ``BINANCE_API_KEY`` and ``BINANCE_API_SECRET`` from the ``.env`` file.
2. Construct an authenticated ``binance.client.Client`` instance.
3. Override the futures base URL to target the testnet endpoint:
       https://testnet.binancefuture.com/fapi
   This override is applied **in addition** to passing ``testnet=True`` so
   the factory works correctly across all supported versions of python-binance.

The client is deliberately stateless and not cached — create a new instance
per CLI invocation (cheap for a single-order bot).
"""

import os

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from dotenv import load_dotenv

from bot.exceptions import ClientInitializationError
from bot.logging_config import get_logger

logger = get_logger(__name__)

# Binance Futures USDT-M Testnet endpoints
_FUTURES_TESTNET_BASE: str = "https://testnet.binancefuture.com"
_FUTURES_TESTNET_FAPI: str = _FUTURES_TESTNET_BASE + "/fapi"
_FUTURES_TESTNET_DATA: str = _FUTURES_TESTNET_BASE + "/futures/data"


def create_client() -> Client:
    """
    Build and return an authenticated Binance client pointed at Futures Testnet.

    Environment variables (loaded from ``.env``)
    --------------------------------------------
    BINANCE_API_KEY    : Testnet API key.
    BINANCE_API_SECRET : Testnet secret key.

    Returns
    -------
    binance.client.Client
        Fully configured, ready-to-use Binance Futures Testnet client.

    Raises
    ------
    ClientInitializationError
        - If either credential environment variable is absent or empty.
        - If ``BinanceAPIException`` or ``BinanceRequestException`` is raised
          during construction.
        - If any other unexpected error occurs.

    Notes
    -----
    ``testnet=True`` switches the internal ``FUTURES_URL`` constant to the
    testnet value in python-binance >= 1.0.16.  The explicit assignment of
    ``client.FUTURES_URL`` below acts as a safety net for older releases.
    """
    load_dotenv()

    api_key: str = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret: str = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key:
        raise ClientInitializationError(
            "BINANCE_API_KEY is not set. "
            "Add it to your .env file (see .env.example)."
        )
    if not api_secret:
        raise ClientInitializationError(
            "BINANCE_API_SECRET is not set. "
            "Add it to your .env file (see .env.example)."
        )

    try:
        # testnet=True sets FUTURES_URL to the testnet endpoint in modern releases
        client: Client = Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=True,
        )

        # Explicit override — ensures correct URL across all python-binance versions
        client.FUTURES_URL = _FUTURES_TESTNET_FAPI
        client.FUTURES_DATA_URL = _FUTURES_TESTNET_DATA

        logger.info(
            "Binance Futures Testnet client initialised | base_url=%s",
            _FUTURES_TESTNET_BASE,
        )
        return client

    except BinanceAPIException as exc:
        logger.error(
            "BinanceAPIException during client init | code=%s msg=%s",
            exc.code, exc.message,
        )
        raise ClientInitializationError(
            f"Binance API error during initialisation [{exc.code}]: {exc.message}"
        ) from exc

    except BinanceRequestException as exc:
        logger.error("BinanceRequestException during client init: %s", exc)
        raise ClientInitializationError(
            f"Binance request error during initialisation: {exc}"
        ) from exc

    except Exception as exc:
        logger.error(
            "Unexpected error during client init: %s", exc, exc_info=True
        )
        raise ClientInitializationError(
            f"Unexpected error initialising client: {exc}"
        ) from exc
