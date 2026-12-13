"""Configuration loader and fail-fast validator."""

from pathlib import Path
from typing import Any

import yaml

from reliable_importer.exceptions import ConfigurationError
from reliable_importer.models import (
    AppConfig,
    LoggingConfig,
    ProcessingConfig,
    RestaurantConfig,
)


def load_config(path: Path) -> AppConfig:
    """Load YAML configuration and validate it fail-fast."""
    try:
        with path.open("r", encoding="utf-8") as file:
            raw: Any = yaml.safe_load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except OSError as error:
        raise ConfigurationError(f"Cannot read configuration file: {path}") from error
    except yaml.YAMLError as error:
        raise ConfigurationError("Invalid YAML configuration") from error

    if not isinstance(raw, dict):
        raise ConfigurationError("Configuration root must be a mapping")

    try:
        raw_categories = raw["restaurant"]["allowed_categories"]
        if not isinstance(raw_categories, list) or not raw_categories:
            raise ConfigurationError("allowed_categories must be a non-empty list")

        categories = frozenset(
            str(item).strip().lower()
            for item in raw_categories
            if str(item).strip()
        )
        if not categories:
            raise ConfigurationError("allowed_categories cannot be empty")

        config = AppConfig(
            input_path=Path(str(raw["input"]["path"])),
            output_path=Path(str(raw["output"]["path"])),
            restaurant=RestaurantConfig(
                allowed_categories=categories,
                min_price=float(raw["restaurant"]["min_price"]),
                max_price=float(raw["restaurant"]["max_price"]),
            ),
            processing=ProcessingConfig(
                skip_invalid=bool(raw["processing"]["skip_invalid"]),
            ),
            logging=LoggingConfig(
                level=str(raw["logging"]["level"]).upper(),
                path=Path(str(raw["logging"]["path"])),
            ),
        )
    except ConfigurationError:
        raise
    except (KeyError, TypeError, ValueError) as error:
        raise ConfigurationError("Configuration structure is invalid") from error

    validate_config(config)
    return config


def validate_config(config: AppConfig) -> None:
    """Validate configuration parameters before running processing."""
    if config.restaurant.min_price < 0:
        raise ConfigurationError("min_price must be >= 0")

    if config.restaurant.max_price <= config.restaurant.min_price:
        raise ConfigurationError("max_price must be greater than min_price")

    if not config.input_path.exists():
        raise ConfigurationError(f"Input file not found: {config.input_path}")

    if not config.input_path.is_file():
        raise ConfigurationError(f"Input path is not a file: {config.input_path}")