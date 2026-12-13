"""Streaming import service with strict/tolerant modes and statistics."""

from collections.abc import Iterator
import logging
from pathlib import Path

from reliable_importer.exceptions import RecordValidationError
from reliable_importer.models import ImportStatistics, Order, RestaurantConfig
from reliable_importer.readers import read_csv_rows
from reliable_importer.validators import parse_order

logger = logging.getLogger(__name__)


def import_orders(
    path: Path,
    *,
    restaurant_config: RestaurantConfig,
    skip_invalid: bool,
    statistics: ImportStatistics,
) -> Iterator[Order]:
    """Stream orders from CSV, validate each record, and update statistics."""
    for line_number, row in read_csv_rows(path):
        statistics.total += 1
        try:
            order = parse_order(
                row,
                line_number=line_number,
                config=restaurant_config,
            )
        except RecordValidationError as error:
            statistics.invalid += 1
            logger.warning(
                "Invalid record at line %s (field=%s): %s",
                error.line_number,
                error.field,
                error,
            )
            if skip_invalid:
                continue
            raise

        statistics.valid += 1
        yield order