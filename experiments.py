"""Experiments 1-5 runner for Lab 05 (Variant 11)."""

from collections.abc import Iterator
import csv
from pathlib import Path
import tempfile
from time import perf_counter
import tracemalloc

from restaurant_orders_io.config import load_config
from restaurant_orders_io.exceptions import (
    ConfigurationError,
    DataExportError,
    RecordValidationError,
)
from restaurant_orders_io.exporters import export_orders_json_atomic
from restaurant_orders_io.models import ImportStatistics, Order, RestaurantRules
from restaurant_orders_io.services import import_orders
from restaurant_orders_io.validators import parse_order


def _rules() -> RestaurantRules:
    return RestaurantRules(
        allowed_categories=frozenset({"starters", "mains", "desserts", "drinks"}),
        min_price=20.0,
        max_price=5000.0,
    )


def _generate_csv(path: Path, valid_count: int, invalid_count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["order_id", "dish", "category", "price", "quantity"])

        for idx in range(1, valid_count + 1):
            writer.writerow([idx, f"Dish {idx}", "mains", 150.0 + (idx % 100), 2])

        for inv in range(1, invalid_count + 1):
            writer.writerow([valid_count + inv, f"Bad Dish {inv}", "mains", "not_a_number", 1])


def experiment_1_strict_vs_tolerant(tmp_dir: Path) -> None:
    print("\n=== ЕКСПЕРИМЕНТ 1: Strict vs Tolerant (1000 valid + 10 invalid) ===")
    csv_path = tmp_dir / "exp1_orders.csv"
    _generate_csv(csv_path, valid_count=1000, invalid_count=10)
    rules = _rules()

    tol_stats = ImportStatistics()
    tol_orders = list(import_orders(csv_path, rules=rules, skip_invalid=True, statistics=tol_stats))
    tol_exit = "Успішне завершення"

    strict_stats = ImportStatistics()
    strict_exported = 0
    try:
        for _ in import_orders(csv_path, rules=rules, skip_invalid=False, statistics=strict_stats):
            strict_exported += 1
        strict_exit = "Успішне завершення"
    except RecordValidationError as err:
        strict_exit = f"Перервано на записі #{strict_stats.total} ({err})"

    print("Параметр               | Strict                          | Tolerant")
    print("-----------------------+---------------------------------+-------------------------")
    print(f"Оброблено записів      | {strict_stats.total:<31} | {tol_stats.total}")
    print(f"Valid                  | {strict_stats.valid:<31} | {tol_stats.valid}")
    print(f"Invalid                | {strict_stats.invalid:<31} | {tol_stats.invalid}")
    print(f"Exported               | {strict_exported:<31} | {len(tol_orders)}")
    print(f"Завершення application | {strict_exit:<31} | {tol_exit}")


def eager_import(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def streaming_import(path: Path) -> Iterator[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def experiment_2_streaming_vs_eager(tmp_dir: Path) -> None:
    print("\n=== ЕКСПЕРИМЕНТ 2: Streaming vs Eager (10k, 100k, 500k) ===")
    print("Records | Eager time (s) | Streaming time (s) | Eager peak RAM (MB) | Streaming peak RAM (MB)")
    print("--------+----------------+--------------------+---------------------+-----------------------")

    for size in (10_000, 100_000, 500_000):
        csv_path = tmp_dir / f"exp2_{size}.csv"
        _generate_csv(csv_path, valid_count=size, invalid_count=0)

        tracemalloc.start()
        t0 = perf_counter()
        eager_rows = eager_import(csv_path)
        _ = sum(int(r["quantity"]) for r in eager_rows)
        eager_time = perf_counter() - t0
        _, eager_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        tracemalloc.start()
        t1 = perf_counter()
        _ = sum(int(r["quantity"]) for r in streaming_import(csv_path))
        stream_time = perf_counter() - t1
        _, stream_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            f"{size:<7} | {eager_time:<14.6f} | {stream_time:<18.6f} | "
            f"{eager_peak / (1024 * 1024):<19.4f} | {stream_peak / (1024 * 1024):.4f}"
        )


def experiment_3_exception_chaining() -> None:
    print("\n=== ЕКСПЕРИМЕНТ 3: Exception chaining ===")
    bad_row = {
        "order_id": "1",
        "dish": "Pizza",
        "category": "mains",
        "price": "wrong",
        "quantity": "1",
    }
    try:
        parse_order(bad_row, line_number=2, rules=_rules())
    except RecordValidationError as exc:
        print(f"Caught RecordValidationError: {exc}")
        print(f"Cause (__cause__): {type(exc.__cause__).__name__}: {exc.__cause__}")


class BrokenOrder:
    order_id = 1
    dish = "Test"
    category = "mains"
    price = 100.0
    quantity = 1
    total_price = 100.0

    def to_dict(self) -> dict[str, object]:
        raise TypeError("Simulated serialization failure mid-export")


def experiment_4_atomic_output(tmp_dir: Path) -> None:
    print("\n=== ЕКСПЕРИМЕНТ 4: Atomic output on export failure ===")
    out_file = tmp_dir / "orders.json"
    initial_orders = [Order(order_id=1, dish="Soup", category="starters", price=90.0, quantity=1)]
    export_orders_json_atomic(initial_orders, out_file)
    before_content = out_file.read_text(encoding="utf-8")

    try:
        export_orders_json_atomic([BrokenOrder()], out_file)  # type: ignore[list-item]
    except DataExportError as err:
        print(f"Caught expected DataExportError: {err}")

    after_content = out_file.read_text(encoding="utf-8")
    leftover_tmp = list(tmp_dir.glob("*.tmp"))
    print(f"Previous output preserved intact: {before_content == after_content}")
    print(f"Leftover .tmp files: {len(leftover_tmp)}")


def experiment_5_config_errors(tmp_dir: Path) -> None:
    print("\n=== ЕКСПЕРИМЕНТ 5: Configuration errors ===")
    cases: list[tuple[str, str | None]] = [
        ("Відсутній config.yaml", None),
        ("Неправильний YAML", "input:\n  path: [unclosed\n"),
        ("Немає ключа input", "output:\n  path: out.json\n"),
        (
            "max_price <= min_price",
            "input:\n  path: data/orders.csv\noutput:\n  path: out.json\n"
            "restaurant:\n  allowed_categories: [mains]\n  min_price: 500\n  max_price: 100\n"
            "processing:\n  skip_invalid: true\nlogging:\n  level: INFO\n  path: logs/app.log\n",
        ),
        (
            "Input file відсутній",
            "input:\n  path: data/missing_file.csv\noutput:\n  path: out.json\n"
            "restaurant:\n  allowed_categories: [mains]\n  min_price: 10\n  max_price: 500\n"
            "processing:\n  skip_invalid: true\nlogging:\n  level: INFO\n  path: logs/app.log\n",
        ),
    ]

    for label, content in cases:
        cfg_path = tmp_dir / f"cfg_{abs(hash(label))}.yaml"
        if content is not None:
            cfg_path.write_text(content, encoding="utf-8")
        try:
            load_config(cfg_path)
            print(f"{label:<28} -> НЕ спрацювала помилка")
        except ConfigurationError as err:
            print(f"{label:<28} -> ConfigurationError: {err}")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        experiment_1_strict_vs_tolerant(tmp_path)
        experiment_2_streaming_vs_eager(tmp_path)
        experiment_3_exception_chaining()
        experiment_4_atomic_output(tmp_path)
        experiment_5_config_errors(tmp_path)


if __name__ == "__main__":
    main()
