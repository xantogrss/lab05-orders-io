"""CLI entry point for restaurant orders import and export."""

import argparse
import logging
from pathlib import Path
import sys

from restaurant_orders_io.config import load_config
from restaurant_orders_io.context import logged_operation
from restaurant_orders_io.exceptions import ApplicationError
from restaurant_orders_io.exporters import export_orders_json_atomic, export_summary_report
from restaurant_orders_io.logging_config import configure_logging
from restaurant_orders_io.models import ImportStatistics
from restaurant_orders_io.services import import_orders

logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse optional CLI arguments."""
    parser = argparse.ArgumentParser(description="Restaurant Orders Importer/Exporter")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config.yaml"),
        help="Path to YAML configuration file (default: config.yaml)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the import/export pipeline and return process exit code."""
    args = parse_args(argv)

    try:
        config = load_config(args.config)
        configure_logging(config.logging.level, config.logging.path)

        statistics = ImportStatistics()
        with logged_operation("Restaurant orders import/export"):
            valid_orders = import_orders(
                config.input_path,
                rules=config.restaurant,
                skip_invalid=config.processing.skip_invalid,
                statistics=statistics,
            )
            exported_count, total_revenue = export_orders_json_atomic(
                valid_orders,
                config.output_path,
            )
            export_summary_report(
                config.summary_path,
                output_path=config.output_path,
                statistics=statistics,
                exported_count=exported_count,
                total_revenue=total_revenue,
                skip_invalid=config.processing.skip_invalid,
            )

        logger.info(
            "Summary | total=%d | valid=%d | invalid=%d | exported=%d | revenue=%.2f",
            statistics.total,
            statistics.valid,
            statistics.invalid,
            exported_count,
            total_revenue,
        )
        return 0

    except ApplicationError as error:
        if logging.getLogger().handlers:
            logger.error("Application error: %s", error)
        else:
            print(f"Application error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
