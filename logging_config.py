"""
bot.logging_config
~~~~~~~~~~~~~~~~~~
Application-wide logging configuration.

Sets up a rotating file handler that writes structured, consistently
formatted log records to ``logs/trading_bot.log``.

Usage
-----
Call ``setup_logging()`` once at application startup (e.g., in ``cli.py``),
then obtain per-module loggers with ``get_logger(__name__)``.

Rotation policy
---------------
- Maximum file size : 5 MB
- Backup count      : 3  (trading_bot.log.1 / .2 / .3)
- Encoding          : UTF-8

Log record format
-----------------
2024-01-15 09:23:41 | INFO     | bot.orders | Order request: {...}
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# ── Constants ─────────────────────────────────────────────────────────────────
_LOG_DIR: str = "logs"
_LOG_FILE: str = os.path.join(_LOG_DIR, "trading_bot.log")
_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s"
_DATE_FMT: str = "%Y-%m-%d %H:%M:%S"
_MAX_BYTES: int = 5 * 1024 * 1024   # 5 MB per file
_BACKUP_COUNT: int = 3               # keep up to three rotated files

# Guard so repeated calls to setup_logging() only update the level
_initialized: bool = False


def setup_logging(log_level: str = "INFO") -> None:
    """
    Initialise the root logger with a rotating file handler.

    Idempotent: subsequent calls only update the active log level; they do
    **not** add duplicate handlers.

    Parameters
    ----------
    log_level:
        One of ``DEBUG``, ``INFO``, ``WARNING``, ``ERROR`` (default ``INFO``).
    """
    global _initialized

    level: int = getattr(logging, log_level.upper(), logging.INFO)
    root: logging.Logger = logging.getLogger()

    if _initialized:
        # Level update only — avoid adding a second handler
        root.setLevel(level)
        for handler in root.handlers:
            handler.setLevel(level)
        return

    os.makedirs(_LOG_DIR, exist_ok=True)

    formatter = logging.Formatter(_FORMAT, datefmt=_DATE_FMT)

    file_handler = RotatingFileHandler(
        _LOG_FILE,
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    root.setLevel(level)
    root.addHandler(file_handler)

    _initialized = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a named module-level logger.

    Always call ``setup_logging()`` before the first call to ``get_logger()``.

    Parameters
    ----------
    name:
        Typically ``__name__`` of the calling module.

    Returns
    -------
    logging.Logger
        A configured logger that writes to the rotating file.
    """
    return logging.getLogger(name)
