"""ICICI Breeze market data helpers.

Credentials are read from environment variables so secrets are never committed:

- ICICI_BREEZE_API_KEY
- ICICI_BREEZE_API_SECRET
- ICICI_BREEZE_SESSION_TOKEN
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Iterable

import pandas as pd

logger = logging.getLogger(__name__)

QUOTE_COLUMNS = [
    "symbol",
    "last_price",
    "change",
    "percent_change",
    "open",
    "high",
    "low",
    "previous_close",
    "volume",
    "updated_at",
]


def icici_credentials_available() -> bool:
    """Return True when all Breeze credentials are configured."""
    return all(
        os.getenv(name)
        for name in [
            "ICICI_BREEZE_API_KEY",
            "ICICI_BREEZE_API_SECRET",
            "ICICI_BREEZE_SESSION_TOKEN",
        ]
    )


def get_missing_icici_credentials() -> list[str]:
    """List missing Breeze credential environment variables."""
    return [
        name
        for name in [
            "ICICI_BREEZE_API_KEY",
            "ICICI_BREEZE_API_SECRET",
            "ICICI_BREEZE_SESSION_TOKEN",
        ]
        if not os.getenv(name)
    ]


def _get_breeze_client():
    try:
        from breeze_connect import BreezeConnect
    except ImportError as exc:
        raise RuntimeError(
            "breeze-connect is not installed. Install requirements.txt before using ICICI live quotes."
        ) from exc

    api_key = os.getenv("ICICI_BREEZE_API_KEY")
    api_secret = os.getenv("ICICI_BREEZE_API_SECRET")
    session_token = os.getenv("ICICI_BREEZE_SESSION_TOKEN")
    if not api_key or not api_secret or not session_token:
        missing = ", ".join(get_missing_icici_credentials())
        raise RuntimeError(f"Missing ICICI Breeze credentials: {missing}")

    breeze = BreezeConnect(api_key=api_key)
    breeze.generate_session(api_secret=api_secret, session_token=session_token)
    return breeze


def _extract_quote_payload(response: object) -> dict:
    if isinstance(response, dict):
        success = response.get("Success")
        if isinstance(success, list) and success:
            return success[0]
        if isinstance(success, dict):
            return success
    return {}


def _first_value(payload: dict, keys: Iterable[str]):
    for key in keys:
        value = payload.get(key)
        if value not in (None, ""):
            return value
    return None


def _as_float(value):
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalise_quote(symbol: str, payload: dict) -> dict:
    last_price = _as_float(
        _first_value(payload, ["ltp", "last_price", "LastTradePrice", "best_bid_price"])
    )
    previous_close = _as_float(
        _first_value(payload, ["previous_close", "prev_close", "close", "close_price"])
    )
    change = _as_float(_first_value(payload, ["change", "net_change"]))
    percent_change = _as_float(
        _first_value(payload, ["percent_change", "change_percentage", "per_change"])
    )

    if change is None and last_price is not None and previous_close is not None:
        change = last_price - previous_close
    if (
        percent_change is None
        and change is not None
        and previous_close not in (None, 0)
    ):
        percent_change = (change / previous_close) * 100

    return {
        "symbol": symbol,
        "last_price": last_price,
        "change": change,
        "percent_change": percent_change,
        "open": _as_float(_first_value(payload, ["open", "open_price"])),
        "high": _as_float(_first_value(payload, ["high", "high_price"])),
        "low": _as_float(_first_value(payload, ["low", "low_price"])),
        "previous_close": previous_close,
        "volume": _as_float(_first_value(payload, ["volume", "total_quantity_traded"])),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_live_quotes(symbols: list[str], exchange_code: str = "NSE") -> pd.DataFrame:
    """Fetch live cash-equity quotes from ICICI Breeze."""
    if not symbols:
        return pd.DataFrame(columns=QUOTE_COLUMNS)

    breeze = _get_breeze_client()
    rows = []
    exchange_code = exchange_code.strip().upper() or "NSE"
    for symbol in symbols:
        stock_code = symbol.strip().upper()
        try:
            response = breeze.get_quotes(
                stock_code=stock_code,
                exchange_code=exchange_code,
                product_type="cash",
                expiry_date="",
                right="",
                strike_price="",
            )
            rows.append(_normalise_quote(stock_code, _extract_quote_payload(response)))
        except Exception as exc:
            logger.exception("Failed to fetch ICICI live quote for %s", stock_code)
            rows.append(
                {
                    "symbol": stock_code,
                    "last_price": None,
                    "change": None,
                    "percent_change": None,
                    "open": None,
                    "high": None,
                    "low": None,
                    "previous_close": None,
                    "volume": None,
                    "updated_at": f"Error: {exc}",
                }
            )

    return pd.DataFrame(rows, columns=QUOTE_COLUMNS)
