"""
Input validation for CLI-supplied order parameters.

Keeping validation separate from both the CLI layer and the API/client
layer means invalid input is rejected before we ever touch the network,
and the rules are easy to unit test in isolation.
"""

import re

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


class ValidationError(Exception):
    """Raised when CLI input fails validation."""


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.match(symbol):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Expected format like 'BTCUSDT' "
            "(uppercase letters/numbers, 5-20 chars)."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be one of {sorted(VALID_SIDES)}.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of {sorted(VALID_ORDER_TYPES)}."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {quantity}.")
    return quantity


def validate_price(price, order_type: str, field_name: str = "price"):
    """
    Price is required for LIMIT and STOP_LIMIT orders, and must not be
    supplied (or is ignored) for MARKET orders.
    """
    if order_type == "MARKET":
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(
            f"'{field_name}' is required and must be a number for {order_type} orders."
        )
    if price <= 0:
        raise ValidationError(f"'{field_name}' must be greater than 0, got {price}.")
    return price


def validate_order_request(symbol, side, order_type, quantity, price=None, stop_price=None):
    """
    Run all validations for a single order request and return a clean,
    normalized dict ready to be passed to the client layer.
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)

    clean_price = validate_price(price, order_type) if order_type in ("LIMIT", "STOP_LIMIT") else None
    clean_stop_price = (
        validate_price(stop_price, order_type, field_name="stop_price")
        if order_type == "STOP_LIMIT"
        else None
    )

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": clean_price,
        "stop_price": clean_stop_price,
    }
