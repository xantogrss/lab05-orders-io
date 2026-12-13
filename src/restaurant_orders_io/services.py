"""Business service layer for streaming import, validation, and statistics."""

from collections.abc import Iterable, Iterator
import logging
from pathlib import Path

from restaurant_orders_io.exceptions import RecordValidationError
from restaurant_orders_io.models import ImportStatistics, Order, RestaurantRules
from restaurant_orders_io.readers import RecordImporter, get_importer_for_path
from restaurant_orders_io.validators import parse_order

logger = logging.getLogger(__name__)


def import_orders(
    path: Path,
    *,
    rules: RestaurantRules,
    skip_invalid: bool,
    statistics: ImportStatistics,
    importer: RecordImporter | None = None,
) -> Iterator[Order]:
    """Stream records from input file, validate them, and yield valid Order instances."""
    active_importer = importer if importer is not None else get_importer_for_path(path)

    for line_number, raw_row in active_importer.read_records(path):
        statistics.total += 1
        try:
            order = parse_order(
                raw_row,
                line_number=line_number,
                rules=rules,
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
            logger.error("Aborting import in strict mode due to invalid record at line %s", error.line_number)
            raise

        statistics.valid += 1
        yield order


def filter_orders_by_category(
    orders: Iterable[Order],
    allowed_categories: set[str] | frozenset[str] | None,
) -> Iterator[Order]:
    """Optionally filter valid orders by a subset of categories."""
    if not allowed_categories:
        yield from orders
        return
    normalized = {c.lower() for c in allowed_categories}
    for order in orders:
        if order.category.lower() in normalized:
            yield order
