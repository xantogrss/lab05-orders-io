"""Data models for orders, configuration, and import statistics."""

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Order:
    """Validated restaurant order domain model."""

    order_id: int
    dish: str
    category: str
    price: float
    quantity: int

    @property
    def total_price(self) -> float:
        """Calculated total cost for this order line."""
        return round(self.price * self.quantity, 2)

    def to_dict(self) -> dict[str, object]:
        """Serialize order fields and computed total to a dictionary."""
        data: dict[str, object] = asdict(self)
        data["total_price"] = self.total_price
        return data


@dataclass(frozen=True, slots=True)
class RestaurantRules:
    """Validation rules for restaurant orders loaded from config."""

    allowed_categories: frozenset[str]
    min_price: float
    max_price: float


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    """Processing behavior settings."""

    skip_invalid: bool


@dataclass(frozen=True, slots=True)
class LoggingConfig:
    """Logging target and level settings."""

    level: str
    path: Path


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Root application configuration."""

    input_path: Path
    output_path: Path
    summary_path: Path
    restaurant: RestaurantRules
    processing: ProcessingConfig
    logging: LoggingConfig


@dataclass
class ImportStatistics:
    """Counters for tracking imported records."""

    total: int = 0
    valid: int = 0
    invalid: int = 0
