"""YAML configuration loader and fail-fast validator."""

from pathlib import Path
from typing import Any

import yaml

from restaurant_orders_io.exceptions import ConfigurationError
from restaurant_orders_io.models import (
    AppConfig,
    LoggingConfig,
    ProcessingConfig,
    RestaurantRules,
)


def load_config(path: Path) -> AppConfig:
    """Load and validate application configuration from a YAML file."""
    try:
        with path.open("r", encoding="utf-8") as file:
            raw: Any = yaml.safe_load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except OSError as error:
        raise ConfigurationError(f"Cannot read configuration file: {path}") from error
    except yaml.YAMLError as error:
        raise ConfigurationError(f"Invalid YAML syntax in {path}") from error

    if not isinstance(raw, dict):
        raise ConfigurationError("Configuration root must be a YAML mapping")

    try:
        input_section = raw["input"]
        output_section = raw["output"]
        restaurant_section = raw["restaurant"]
        processing_section = raw["processing"]
        logging_section = raw["logging"]

        raw_categories = restaurant_section["allowed_categories"]
        if not isinstance(raw_categories, list) or not raw_categories:
            raise ConfigurationError("restaurant.allowed_categories must be a non-empty list")

        categories = frozenset(str(cat).strip().lower() for cat in raw_categories if str(cat).strip())
        if not categories:
            raise ConfigurationError("restaurant.allowed_categories cannot contain only empty values")

        min_price = float(restaurant_section["min_price"])
        max_price = float(restaurant_section["max_price"])
        skip_invalid_raw = processing_section["skip_invalid"]
        if not isinstance(skip_invalid_raw, bool):
            raise ConfigurationError("processing.skip_invalid must be a boolean (true/false)")

        summary_raw = output_section.get("summary_path")
        output_path = Path(str(output_section["path"]))
        summary_path = (
            Path(str(summary_raw))
            if summary_raw
            else output_path.with_name(f"{output_path.stem}_summary.json")
        )

        config = AppConfig(
            input_path=Path(str(input_section["path"])),
            output_path=output_path,
            summary_path=summary_path,
            restaurant=RestaurantRules(
                allowed_categories=categories,
                min_price=min_price,
                max_price=max_price,
            ),
            processing=ProcessingConfig(
                skip_invalid=skip_invalid_raw,
            ),
            logging=LoggingConfig(
                level=str(logging_section["level"]).upper(),
                path=Path(str(logging_section["path"])),
            ),
        )
    except ConfigurationError:
        raise
    except (KeyError, TypeError, ValueError) as error:
        raise ConfigurationError("Configuration structure or field types are invalid") from error

    validate_config(config)
    return config


def validate_config(config: AppConfig) -> None:
    """Validate configuration values early (fail-fast)."""
    valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if config.logging.level not in valid_levels:
        raise ConfigurationError(f"Unsupported logging level: {config.logging.level}")

    if config.restaurant.min_price < 0:
        raise ConfigurationError("restaurant.min_price must be >= 0")

    if config.restaurant.max_price <= config.restaurant.min_price:
        raise ConfigurationError("restaurant.max_price must be greater than min_price")

    if not config.input_path.exists():
        raise ConfigurationError(f"Input file does not exist: {config.input_path}")

    if not config.input_path.is_file():
        raise ConfigurationError(f"Input path is not a file: {config.input_path}")
