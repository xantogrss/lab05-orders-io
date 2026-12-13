"""Validation and parsing logic for restaurant orders (Variant 11)."""

import math
from typing import Any

from reliable_importer.exceptions import RecordValidationError
from reliable_importer.models import Order, RestaurantConfig


def parse_order(
    row: dict[str, Any],
    *,
    line_number: int,
    config: RestaurantConfig,
) -> Order:
    """Validate raw record fields and return an Order domain object."""
    raw_id = str(row.get("order_id", "")).strip()
    try:
        order_id = int(raw_id)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid order_id '{raw_id}': must be an integer",
            line_number=line_number,
            field="order_id",
        ) from error

    if order_id <= 0:
        raise RecordValidationError(
            f"Invalid order_id '{order_id}': must be > 0",
            line_number=line_number,
            field="order_id",
        )

    dish = str(row.get("dish", "")).strip()
    if not dish:
        raise RecordValidationError(
            "Dish name is empty",
            line_number=line_number,
            field="dish",
        )

    category = str(row.get("category", "")).strip().lower()
    if category not in config.allowed_categories:
        raise RecordValidationError(
            f"Invalid category '{category}'",
            line_number=line_number,
            field="category",
        )

    raw_price = str(row.get("price", "")).strip()
    try:
        price = float(raw_price)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid price '{raw_price}': must be a number",
            line_number=line_number,
            field="price",
        ) from error

    if math.isnan(price) or math.isinf(price) or price <= 0:
        raise RecordValidationError(
            f"Price must be > 0, got {price}",
            line_number=line_number,
            field="price",
        )

    if not (config.min_price <= price <= config.max_price):
        raise RecordValidationError(
            f"Price {price} outside allowed range [{config.min_price}, {config.max_price}]",
            line_number=line_number,
            field="price",
        )

    raw_quantity = str(row.get("quantity", "")).strip()
    try:
        quantity = int(raw_quantity)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid quantity '{raw_quantity}': must be an integer",
            line_number=line_number,
            field="quantity",
        ) from error

    if quantity <= 0:
        raise RecordValidationError(
            f"Quantity must be > 0, got {quantity}",
            line_number=line_number,
            field="quantity",
        )

    return Order(
        order_id=order_id,
        dish=dish,
        category=category,
        price=price,
        quantity=quantity,
    )