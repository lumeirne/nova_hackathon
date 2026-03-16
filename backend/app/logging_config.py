"""Application logging configuration for CityPulse backend."""

import logging
from logging.handlers import RotatingFileHandler

from app.config import PROJECT_ROOT

LOG_FILE_PATH = PROJECT_ROOT / "backend.log"


def setup_logging() -> None:
    """Configure root logging to console and backend.log file once."""
    if getattr(setup_logging, "_configured", False):
        return

    log_level = logging.INFO
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        LOG_FILE_PATH,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    setup_logging._configured = True
