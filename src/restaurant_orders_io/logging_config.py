"""Logging setup for file and console output."""

import logging
from pathlib import Path


def configure_logging(level: str, log_path: Path) -> None:
    """Configure root logger with UTF-8 file and stream handlers."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
