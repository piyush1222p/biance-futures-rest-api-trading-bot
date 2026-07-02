"""
Order placement logic. Translates a validated order request dict into
the correct Binance Futures API call parameters, and formats the
response for display.
"""

from requests.exceptions import RequestException

from bot.client import BinanceAPIError, BinanceFuturesTestnetClient
from bot.logging_config import setup_logger

logger = setup_logger(__name__)


class OrderPlacementError(Exception):
    """Raised when an order could not be placed, wrapping the root cause."""


def build_order_params(order: dict) -> dict:
    """
    Convert a validated, normalized order dict (from validators.py) into
    the parameter set expected by Binance's Futures REST order endpoint.
    """
    params = {
        "symbol": order["symbol"],
        "side": order["side"],
        "type": order["order_type"] if order["order_type"] != "STOP_LIMIT" else "STOP",
        "quantity": order["quantity"],
    }

    if order["order_type"] == "LIMIT":
        params["price"] = order["price"]
        params["timeInForce"] = "GTC"

    elif order["order_type"] == "STOP_LIMIT":
        # Binance Futures uses type=STOP for a stop-limit order:
        # it needs both a trigger stopPrice and a limit price.
        params["price"] = order["price"]
        params["stopPrice"] = order["stop_price"]
        params["timeInForce"] = "GTC"

    return params


def print_order_summary(order: dict) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol      : {order['symbol']}")
    print(f"  Side        : {order['side']}")
    print(f"  Type        : {order['order_type']}")
    print(f"  Quantity    : {order['quantity']}")
    if order.get("price") is not None:
        print(f"  Price       : {order['price']}")
    if order.get("stop_price") is not None:
        print(f"  Stop Price  : {order['stop_price']}")
    print("------------------------------\n")


def print_order_result(response: dict) -> None:
    print("--- Order Response ---")
    print(f"  Order ID     : {response.get('orderId')}")
    print(f"  Status       : {response.get('status')}")
    print(f"  Executed Qty : {response.get('executedQty')}")
    avg_price = response.get("avgPrice")
    if avg_price is not None:
        print(f"  Avg Price    : {avg_price}")
    print("-----------------------\n")
    print("SUCCESS: Order placed on Binance Futures Testnet.\n")


def place_order(order: dict, client: BinanceFuturesTestnetClient = None) -> dict:
    """
    Place a single validated order. Prints a summary, sends the request,
    prints the result, and returns the raw API response.

    On failure, logs the error, prints a clear failure message, and
    raises OrderPlacementError so the CLI can set a non-zero exit code.
    """
    client = client or BinanceFuturesTestnetClient()

    print_order_summary(order)
    params = build_order_params(order)

    try:
        response = client.place_order(**params)
    except BinanceAPIError as exc:
        print(f"FAILURE: Binance rejected the order -> {exc}\n")
        raise OrderPlacementError(str(exc)) from exc
    except RequestException as exc:
        print(f"FAILURE: Network error while contacting Binance -> {exc}\n")
        raise OrderPlacementError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - final safety net, always logged
        logger.exception("Unexpected error while placing order.")
        print(f"FAILURE: Unexpected error -> {exc}\n")
        raise OrderPlacementError(str(exc)) from exc

    print_order_result(response)
    return response
