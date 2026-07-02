"""
Reusable Binance Futures Testnet REST client.

This module intentionally avoids exchange SDKs. It signs Binance Futures
REST requests directly with HMAC SHA256 and keeps the API layer isolated
from order/CLI code.
"""

import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests
from requests import Response, Session
from requests.exceptions import RequestException

from bot.logging_config import setup_logger

logger = setup_logger(__name__)

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 5000
DEFAULT_TIMEOUT = 10


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-success API response."""

    def __init__(self, message: str, status_code: int | None = None, code: int | None = None):
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class BinanceFuturesTestnetClient:
    """Minimal REST client for Binance USDT-M Futures Testnet."""

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = FUTURES_TESTNET_BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
        session: Session | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()

        if not self.api_key or not self.api_secret:
            raise RuntimeError(
                "Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "as environment variables (or in a .env file)."
            )

        self._session.headers.update({"X-MBX-APIKEY": self.api_key})
        logger.debug("Initialized Binance Futures Testnet REST client.")

    def place_order(self, **params: Any) -> dict[str, Any]:
        """
        Place a Binance Futures order and return the raw JSON response.

        Supported order types are controlled by the validated parameters
        produced in orders.py: MARKET, LIMIT, and STOP_LIMIT mapped to STOP.
        """
        logger.info("Sending order request: %s", params)
        try:
            response = self._signed_request("POST", "/fapi/v1/order", params)
            logger.info("Order response received: %s", response)
            return response
        except BinanceAPIError as exc:
            logger.error("Binance API rejected the order: %s", exc)
            raise
        except RequestException as exc:
            logger.error("Network error while placing order: %s", exc)
            raise

    def get_account_balance(self) -> list[dict[str, Any]]:
        """Return the account balance from the Futures Testnet REST API."""
        try:
            response = self._signed_request("GET", "/fapi/v2/balance")
        except (BinanceAPIError, RequestException) as exc:
            logger.error("Failed to fetch account balance: %s", exc)
            raise

        if not isinstance(response, list):
            raise BinanceAPIError("Unexpected balance response format from Binance.")
        return response

    def _signed_request(
        self, method: str, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """Send a signed REST request and parse the JSON response."""
        request_params = self._build_signed_params(params or {})
        url = f"{self.base_url}{path}"
        logger.debug("REST %s %s params=%s", method.upper(), path, self._safe_log_params(request_params))

        response = self._session.request(
            method=method.upper(),
            url=url,
            params=request_params,
            timeout=self.timeout,
        )
        return self._handle_response(response)

    def _build_signed_params(self, params: dict[str, Any]) -> dict[str, Any]:
        """Add timestamp, recvWindow, and HMAC SHA256 signature to request params."""
        signed_params = {
            key: value
            for key, value in params.items()
            if value is not None
        }
        signed_params.setdefault("recvWindow", DEFAULT_RECV_WINDOW)
        signed_params["timestamp"] = self._timestamp_ms()

        query_string = urlencode(signed_params, doseq=True)
        signed_params["signature"] = self._sign(query_string)
        return signed_params

    def _sign(self, query_string: str) -> str:
        """Return a Binance-compatible HMAC SHA256 signature."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _timestamp_ms() -> int:
        """Return the current Unix timestamp in milliseconds."""
        return int(time.time() * 1000)

    @staticmethod
    def _safe_log_params(params: dict[str, Any]) -> dict[str, Any]:
        """Mask the request signature before writing debug logs."""
        safe_params = dict(params)
        if "signature" in safe_params:
            safe_params["signature"] = "***"
        return safe_params

    @staticmethod
    def _handle_response(response: Response) -> dict[str, Any] | list[dict[str, Any]]:
        """Return decoded JSON for successful responses or raise a useful API error."""
        try:
            payload = response.json()
        except ValueError as exc:
            message = f"Binance returned a non-JSON response ({response.status_code})."
            raise BinanceAPIError(message, status_code=response.status_code) from exc

        if response.ok:
            return payload

        if isinstance(payload, dict):
            code = payload.get("code")
            msg = payload.get("msg", "Unknown Binance API error")
            raise BinanceAPIError(
                f"{msg} (status={response.status_code}, code={code})",
                status_code=response.status_code,
                code=code,
            )

        raise BinanceAPIError(
            f"Binance API request failed with status {response.status_code}.",
            status_code=response.status_code,
        )
