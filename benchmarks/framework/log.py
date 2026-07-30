"""Logging helpers for benchmark runs."""

from __future__ import annotations

import logging
import sys
from typing import Optional

LOG_FORMAT = "[%(asctime)s] %(levelname)-5s bench: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def configure_logging(*, quiet: bool = False, verbose: bool = False) -> None:
    global _configured
    level = logging.WARNING if quiet else (logging.DEBUG if verbose else logging.INFO)
    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        stream=sys.stderr,
        force=True,
    )
    _configured = True


def get_logger(name: Optional[str] = None) -> logging.Logger:
    if not _configured:
        configure_logging()
    return logging.getLogger(name or "bench")
