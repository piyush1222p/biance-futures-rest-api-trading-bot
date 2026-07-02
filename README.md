# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places MARKET, LIMIT, and
STOP_LIMIT (bonus) orders on Binance Futures Testnet, with input validation,
structured logging, and clean console output.

The Binance integration is implemented directly against the official
USDT-M Futures REST API. The Binance Futures integration is implemented directly using the official Binance USDT-M Futures REST API with signed requests.; authenticated requests are
timestamped and signed locally with HMAC SHA256.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance Futures REST client (API layer)
    orders.py           # order placement logic
    validators.py       # input validation
    logging_config.py   # logging setup (console + rotating file)
  cli.py                 # CLI entry point (command layer)
  requirements.txt
  .env.example
  README.md
  logs/                  # created automatically, contains trading_bot.log
```

## Setup Steps

1. **Create a Binance Futures Testnet account**
   Go to https://testnet.binancefuture.com and register / log in (you can
   usually sign in with a GitHub account).

2. **Generate API credentials**
   On the testnet site, generate an API Key and Secret from your account
   dashboard. Keep these safe — do not commit them anywhere.

3. **Clone this repo and install dependencies**
   ```bash
   git clone <your-repo-url>
   cd trading_bot
   python3 -m venv venv
   source venv/bin/activate      # on Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Configure credentials**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and paste in your testnet API key/secret:
   ```
   BINANCE_API_KEY=your_testnet_api_key_here
   BINANCE_API_SECRET=your_testnet_api_secret_here
   ```

5. **Fund your testnet futures wallet** (if needed)
   The testnet UI usually has a faucet button to top up your USDT-M futures
   balance with test funds.

## How to Run — Examples

**Market order (BUY):**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order (SELL):**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000
```

**Stop-limit order (bonus order type):**
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \
    --quantity 0.01 --price 65000 --stop-price 65500
```

Each run prints:
- an **order request summary** before sending
- the **order response** (orderId, status, executedQty, avgPrice if available)
- a clear **SUCCESS** or **FAILURE** message

All requests, responses, and errors are also written to `logs/trading_bot.log`
(rotating file, up to 5MB × 3 backups) with timestamps.

## Error Handling

- **Invalid CLI input** (bad symbol format, invalid side/type, non-numeric or
  non-positive quantity/price, missing price for LIMIT orders, missing
  stop-price for STOP_LIMIT orders) is caught by `bot/validators.py` before
  any network call is made, and prints an `INVALID INPUT:` message.
- **Binance API errors** (e.g. insufficient balance, invalid symbol on the
  exchange, precision errors) are caught by the REST client, wrapped in
  `BinanceAPIError`, and printed as `FAILURE: Binance rejected the
  order -> ...`.
- **Network failures** (timeouts, connection errors) are caught via
  `requests.exceptions.RequestException` and printed as `FAILURE: Network
  error while contacting Binance -> ...`.
- **Missing/invalid API credentials** raise a clear `CONFIGURATION ERROR:`
  message instead of a raw traceback.

## Assumptions

- Only **USDT-M Futures** are supported (as specified in the task), using
  Binance Futures Testnet REST endpoints:
  - `POST /fapi/v1/order` for order placement
  - `GET /fapi/v2/balance` for account balance checks
- Signed requests include `timestamp`, `recvWindow`, and an HMAC SHA256
  `signature` generated from the query string with `BINANCE_API_SECRET`.
- LIMIT and STOP_LIMIT orders use `timeInForce=GTC` (Good-Til-Cancelled).
- STOP_LIMIT is implemented as Binance Futures' `STOP` order type (which
  requires both `price` and `stopPrice`), since Binance Futures does not
  have a separate literal "STOP_LIMIT" type — this is the correct mapping.
- Quantity/price precision (lot size, tick size) is assumed to already
  match the symbol's exchange filters; the bot does not auto-round to
  exchange step sizes. If Binance rejects an order for a precision error,
  it will surface as a `FAILURE:` message from the API layer.
- `.env` is used for local credential storage and is excluded via
  `.gitignore` — it should never be committed.

## Bonus Implemented

- **Third order type**: STOP_LIMIT, via `--type STOP_LIMIT --price <limit> --stop-price <trigger>`.
- **Enhanced CLI UX**: clear pre-flight order summary, human-readable
  validation error messages, and consistent SUCCESS/FAILURE output.
