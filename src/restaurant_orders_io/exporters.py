"""Atomic JSON exporters for orders and summary reports."""

from collections.abc import Iterable
import json
import os
from pathlib import Path

from restaurant_orders_io.exceptions import DataExportError
from restaurant_orders_io.models import ImportStatistics, Order


def _temp_path_for(target: Path) -> Path:
    """Create a unique temporary file path in the same directory as target."""
    return target.with_name(f".{target.name}.{os.getpid()}.tmp")


def export_orders_json_atomic(
    orders: Iterable[Order],
    output_path: Path,
) -> tuple[int, float]:
    """Stream Order objects into a JSON array atomically.

    Returns (exported_count, total_revenue).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = _temp_path_for(output_path)

    count = 0
    total_revenue = 0.0

    try:
        with temp_path.open("w", encoding="utf-8") as file:
            file.write("[\n")
            first = True
            for order in orders:
                if not first:
                    file.write(",\n")
                json.dump(order.to_dict(), file, ensure_ascii=False, indent=2)
                first = False
                count += 1
                total_revenue = round(total_revenue + order.total_price, 2)
            file.write("\n]\n")
            file.flush()
            os.fsync(file.fileno())

        temp_path.replace(output_path)
    except (OSError, TypeError, ValueError) as error:
        temp_path.unlink(missing_ok=True)
        raise DataExportError(f"Failed atomic export to '{output_path}': {error}") from error

    return count, total_revenue


def export_summary_report(
    summary_path: Path,
    *,
    output_path: Path,
    statistics: ImportStatistics,
    exported_count: int,
    total_revenue: float,
    skip_invalid: bool,
) -> None:
    """Atomically write a JSON summary report of the import/export run."""
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = _temp_path_for(summary_path)

    report_payload: dict[str, object] = {
        "output_file": str(output_path),
        "mode": "tolerant" if skip_invalid else "strict",
        "records_total": statistics.total,
        "records_valid": statistics.valid,
        "records_invalid": statistics.invalid,
        "records_exported": exported_count,
        "total_revenue": total_revenue,
    }

    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(report_payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        temp_path.replace(summary_path)
    except (OSError, TypeError, ValueError) as error:
        temp_path.unlink(missing_ok=True)
        raise DataExportError(f"Failed atomic summary export to '{summary_path}': {error}") from error
