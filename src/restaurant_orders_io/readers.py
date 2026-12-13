"""Streaming file readers and importer protocol implementations."""

from collections.abc import Iterator
import csv
import json
from pathlib import Path
from typing import Protocol

import yaml

from restaurant_orders_io.exceptions import DataImportError


class RecordImporter(Protocol):
    """Structural interface for streaming record importers."""

    def read_records(self, path: Path) -> Iterator[tuple[int, dict[str, object]]]:
        """Yield (line_number, raw_record) pairs without loading whole dataset into RAM."""
        ...


class CsvOrderImporter:
    """Streaming CSV importer yielding one row at a time."""

    def read_records(self, path: Path) -> Iterator[tuple[int, dict[str, object]]]:
        try:
            with path.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames is None:
                    raise DataImportError(f"CSV file has no header row: {path}")
                for line_number, row in enumerate(reader, start=2):
                    yield line_number, {k: v for k, v in row.items()}
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            raise DataImportError(f"Cannot read CSV input file '{path}': {error}") from error


class JsonOrderImporter:
    """Importer for JSON array or JSON Lines (.jsonl) files."""

    def read_records(self, path: Path) -> Iterator[tuple[int, dict[str, object]]]:
        try:
            if path.suffix.lower() == ".jsonl":
                with path.open("r", encoding="utf-8") as file:
                    for line_number, line in enumerate(file, start=1):
                        stripped = line.strip()
                        if not stripped:
                            continue
                        item = json.loads(stripped)
                        if not isinstance(item, dict):
                            raise DataImportError(
                                f"Expected JSON object at line {line_number} in {path}"
                            )
                        yield line_number, item
            else:
                with path.open("r", encoding="utf-8") as file:
                    payload = json.load(file)
                if not isinstance(payload, list):
                    raise DataImportError(f"Expected top-level JSON list in {path}")
                for idx, item in enumerate(payload, start=1):
                    if not isinstance(item, dict):
                        raise DataImportError(f"Expected JSON object at item #{idx} in {path}")
                    yield idx, item
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise DataImportError(f"Cannot read JSON input file '{path}': {error}") from error


class YamlOrderImporter:
    """Importer for YAML files containing a list of order mappings."""

    def read_records(self, path: Path) -> Iterator[tuple[int, dict[str, object]]]:
        try:
            with path.open("r", encoding="utf-8") as file:
                payload = yaml.safe_load(file)
            if not isinstance(payload, list):
                raise DataImportError(f"Expected top-level YAML list in {path}")
            for idx, item in enumerate(payload, start=1):
                if not isinstance(item, dict):
                    raise DataImportError(f"Expected YAML mapping at item #{idx} in {path}")
                yield idx, item
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
            raise DataImportError(f"Cannot read YAML input file '{path}': {error}") from error


def get_importer_for_path(path: Path) -> RecordImporter:
    """Select importer implementation based on file extension."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return CsvOrderImporter()
    if suffix in {".json", ".jsonl"}:
        return JsonOrderImporter()
    if suffix in {".yaml", ".yml"}:
        return YamlOrderImporter()
    raise DataImportError(f"Unsupported input file format '{suffix}' for {path}")


def read_csv_rows(path: Path) -> Iterator[tuple[int, dict[str, object]]]:
    """Convenience streaming CSV generator."""
    return CsvOrderImporter().read_records(path)
