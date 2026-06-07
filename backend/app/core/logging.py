"""
KrishiNect - core/logging.py

Purpose:
    Structured logging configuration for API and background tasks.

Responsibilities:
    - Configure log format, level, and handlers
    - Correlation ID support for request tracing

Future Dependencies:
    - logging_middleware, main.py startup
    - Future OpenTelemetry integration

TODOs:
    - Use structlog or JSON logging for production
    - Bind request_id in middleware context
"""

import logging
from typing import Optional

from app.core.config import get_settings


def setup_logging(log_level: Optional[str] = None) -> None:
    """Configure root logger. TODO: extend with file/JSON handlers."""
    level = log_level or get_settings().LOG_LEVEL
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: str) -> logging.Logger:
    """Return a named logger for modules."""
    return logging.getLogger(name)
