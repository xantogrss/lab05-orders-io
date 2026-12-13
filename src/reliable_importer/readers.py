"""Streaming readers for CSV, JSON/JSONL, and YAML."""

from collections.abc import Iterator
import csv
import json
from pathlib import Path
from typing import Protocol

import yaml

from reliable_importer.exceptions import DataImportError


class Importer(Protocol):
    """Protocol for record importers."""

    def read(self, path: Path) -> Iterator[dict[str, object]]:
        """Yield raw records one by one."""
        ...


class CsvImporter:
    """Streaming CSV reader yielding line numbers and row dictionaries."""

    def read_rows(self, path: Path) -> Iterator[tuple[int, dict[str, str]]]:
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames is None:
                    raise DataImportError(f"Missing CSV header in {path}")
                for line_number, row in enumerate(reader, start=2):
                    yield line_number, dict(row)
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            raise DataImportError(f"Cannot read input file: {path}") from error

    def read(self, path: Path) -> Iterator[dict[str, object]]:
        for _, row in self.read_rows(path):
            yield {k: v for k, v in row.items()}


class JsonImporter:
    """Reader for JSON arrays and JSON Lines (.jsonl)."""

    def read(self, path: Path) -> Iterator[dict[str, object]]:
        try:
            if path.suffix.lower() == ".jsonl":
                with path.open("r", encoding="utf-8") as file:
                    for line_number, line in enumerate(file, start=1):
                        if not line.strip():
                            continue
                        item = json.loads(line)
                        if not isinstance(item, dict):
                            raise DataImportError(f"Invalid JSON object at line {line_number}")
                        yield item
            else:
                with path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
                if not isinstance(data, list):
                    raise DataImportError("JSON root must be a list")
                for item in data:
                    if not isinstance(item, dict):
                        raise DataImportError("JSON element must be an object")
                    yield item
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise DataImportError(f"Cannot read JSON file: {path}") from error


class YamlImporter:
    """Reader for YAML lists of records."""

    def read(self, path: Path) -> Iterator[dict[str, object]]:
        try:
            with path.open("r", encoding="utf-8") as file:
                data = yaml.safe_load(file)
            if not isinstance(data, list):
                raise DataImportError("YAML root must be a list")
            for item in data:
                if not isinstance(item, dict):
                    raise DataImportError("YAML element must be a mapping")
                yield item
        except DataImportError:
            raise
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
            raise DataImportError(f"Cannot read YAML file: {path}") from error


def read_csv_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    """Stream CSV rows with line numbers starting at 2."""
    return CsvImporter().read_rows(path)


def get_importer(path: Path) -> Importer:
    """Select importer by file extension."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return CsvImporter()
    if suffix in {".json", ".jsonl"}:
        return JsonImporter()
    if suffix in {".yaml", ".yml"}:
        return YamlImporter()
    raise DataImportError(f"Unsupported file format: {suffix}")