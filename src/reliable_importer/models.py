"""Domain models, configuration models, and import statistics."""

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Order:
    """Restaurant order domain entity."""

    order_id: int
    dish: str
    category: str
    price: float
    quantity: int

    @property
    def total_price(self) -> float:
        """Total price for this order item."""
        return round(self.price * self.quantity, 2)

    def to_dict(self) -> dict[str, object]:
        """Convert domain object to dictionary for serialization."""
        data: dict[str, object] = asdict(self)
        data["total_price"] = self.total_price
        return data


@dataclass(frozen=True, slots=True)
class RestaurantConfig:
    """Allowed categories and price range from YAML configuration."""

    allowed_categories: frozenset[str]
    min_price: float
    max_price: float


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    """Processing mode configuration."""

    skip_invalid: bool


@dataclass(frozen=True, slots=True)
class LoggingConfig:
    """Logging configuration."""

    level: str
    path: Path


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Top-level application configuration."""

    input_path: Path
    output_path: Path
    restaurant: RestaurantConfig
    processing: ProcessingConfig
    logging: LoggingConfig


@dataclass
class ImportStatistics:
    """Statistics of processed records."""

    total: int = 0
    valid: int = 0
    invalid: int = 0