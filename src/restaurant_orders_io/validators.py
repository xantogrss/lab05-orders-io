"""Validation and parsing of restaurant order records."""

import math
from typing import Any

from restaurant_orders_io.exceptions import RecordValidationError
from restaurant_orders_io.models import Order, RestaurantRules


def _clean_str(raw: dict[str, Any], key: str, line_number: int) -> str:
    if key not in raw or raw[key] is None:
        raise RecordValidationError(
            f"Missing required field '{key}'",
            line_number=line_number,
            field=key,
        )
    return str(raw[key]).strip()


def parse_order(
    raw_row: dict[str, Any],
    *,
    line_number: int,
    rules: RestaurantRules,
) -> Order:
    """Parse and validate a single raw record into an Order domain object."""
    order_id_str = _clean_str(raw_row, "order_id", line_number)
    try:
        order_id = int(order_id_str)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid order_id '{order_id_str}': must be an integer",
            line_number=line_number,
            field="order_id",
        ) from error

    if order_id <= 0:
        raise RecordValidationError(
            f"Invalid order_id '{order_id}': must be > 0",
            line_number=line_number,
            field="order_id",
        )

    dish = _clean_str(raw_row, "dish", line_number)
    if not dish:
        raise RecordValidationError(
            "Dish name must not be empty",
            line_number=line_number,
            field="dish",
        )

    category = _clean_str(raw_row, "category", line_number).lower()
    if category not in rules.allowed_categories:
        allowed_list = ", ".join(sorted(rules.allowed_categories))
        raise RecordValidationError(
            f"Invalid category '{category}': allowed values are [{allowed_list}]",
            line_number=line_number,
            field="category",
        )

    price_str = _clean_str(raw_row, "price", line_number)
    try:
        price = float(price_str)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid price '{price_str}': must be a number",
            line_number=line_number,
            field="price",
        ) from error

    if math.isnan(price) or math.isinf(price) or price <= 0:
        raise RecordValidationError(
            f"Invalid price '{price}': must be > 0",
            line_number=line_number,
            field="price",
        )

    if price < rules.min_price or price > rules.max_price:
        raise RecordValidationError(
            f"Price {price} is outside allowed range [{rules.min_price}, {rules.max_price}]",
            line_number=line_number,
            field="price",
        )

    quantity_str = _clean_str(raw_row, "quantity", line_number)
    try:
        quantity = int(quantity_str)
    except ValueError as error:
        raise RecordValidationError(
            f"Invalid quantity '{quantity_str}': must be an integer",
            line_number=line_number,
            field="quantity",
        ) from error

    if quantity <= 0:
        raise RecordValidationError(
            f"Invalid quantity '{quantity}': must be > 0",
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
