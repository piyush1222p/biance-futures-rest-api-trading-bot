"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000

Stop-limit order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\
        --quantity 0.01 --price 65000 --stop-price 65500
"""

import argparse
import sys

from dotenv import load_dotenv

from bot.logging_config import setup_logger
from bot.orders import OrderPlacementError, place_order
from bot.validators import ValidationError, validate_order_request

logger = setup_logger(__name__)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet.",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", required=False, help="Required for LIMIT / STOP_LIMIT orders")
    parser.add_argument(
        "--stop-price", dest="stop_price", required=False, help="Required for STOP_LIMIT orders"
    )
    return parser


def main(argv=None) -> int:
    load_dotenv()  # picks up BINANCE_API_KEY / BINANCE_API_SECRET from a .env file if present

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        order = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"INVALID INPUT: {exc}")
        return 1

    try:
        place_order(order)
    except OrderPlacementError:
        # Already logged and printed inside orders.py
        return 1
    except RuntimeError as exc:
        # e.g. missing API credentials
        logger.error("Configuration error: %s", exc)
        print(f"CONFIGURATION ERROR: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
