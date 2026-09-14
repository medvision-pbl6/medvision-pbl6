"""Centralized logging configuration for MedVision backend."""

import logging
import sys

from app.core.config import settings


def setup_logging() -> None:
    """Configure logging for the application.

    Uses structured format with timestamp, level, logger name, and message.
    Log level is controlled via the LOG_LEVEL environment variable.
    """
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format=log_format,
        datefmt=date_format,
        stream=sys.stdout,
    )

    # Suppress noisy loggers in development
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
