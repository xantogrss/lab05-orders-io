"""Atomic streaming JSON exporter."""

from collections.abc import Iterable
import json
from pathlib import Path

from reliable_importer.exceptions import DataExportError
from reliable_importer.models import Order


def export_orders_json(
    orders: Iterable[Order],
    path: Path,
) -> int:
    """Export valid orders to JSON atomically via a temporary .tmp file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    count = 0

    try:
        with temporary.open("w", encoding="utf-8") as file:
            file.write("[\n")
            first = True
            for order in orders:
                if not first:
                    file.write(",\n")
                json.dump(order.to_dict(), file, ensure_ascii=False, indent=2)
                first = False
                count += 1
            file.write("\n]\n")
        temporary.replace(path)
    except (OSError, TypeError, ValueError) as error:
        temporary.unlink(missing_ok=True)
        raise DataExportError(f"Cannot export data to {path}") from error

    return count