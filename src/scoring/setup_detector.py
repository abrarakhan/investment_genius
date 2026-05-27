import pandas as pd
import logging

logger = logging.getLogger(__name__)


def _latest_row(df: pd.DataFrame) -> pd.Series:
    """Return the most recent row of the DataFrame.
    Assumes the DataFrame is sorted chronologically (oldest → newest).
    """
    if df.empty:
        raise ValueError("DataFrame is empty")
    return df.iloc[-1]


def detect_setup(df: pd.DataFrame) -> dict:
    """Detect a simple swing‑trade setup based on technical indicators.

    Parameters
    ----------
    df: pd.DataFrame
        Must contain the columns added by ``add_indicators``:
        ``close``, ``high``, ``ema20``, ``ema50``, ``rsi14``,
        ``volume_ratio``, ``price_change_5d``.
        The DataFrame should be ordered chronologically (oldest first).

    Returns
    -------
    dict
        ``{"setup_type": str, "reason": str, "valid": bool}``
        ``setup_type`` is one of ``"breakout"``, ``"pullback"``, ``"momentum"``
        or ``"none"`` when no condition matches.
        ``reason`` provides a short explanation of why the setup was (or was not) detected.
    """
    # Guard against empty or malformed input
    required = {
        "close",
        "high",
        "ema20",
        "ema50",
        "rsi14",
        "volume_ratio",
        "price_change_5d",
    }
    missing = required - set(df.columns.str.lower())
    if missing:
        logger.error("Missing required columns for setup detection: %s", missing)
        return {"setup_type": "none", "reason": f"Missing columns: {missing}", "valid": False}

    if df.empty:
        return {"setup_type": "none", "reason": "Empty DataFrame", "valid": False}

    df = df.copy()
    df.columns = [c.lower() for c in df.columns]

    try:
        latest = _latest_row(df)
    except Exception as exc:
        logger.exception("Failed to obtain latest row: %s", exc)
        return {"setup_type": "none", "reason": "Unable to get latest row", "valid": False}

    # 1️⃣ Breakout: close > previous 20‑day high AND volume_ratio > 1.5
    # Exclude the current candle; otherwise a normal OHLC row can almost never
    # break above its own high.
    previous_20_high = df["high"].shift(1).rolling(window=20, min_periods=1).max().iloc[-1]
    if pd.notna(previous_20_high) and latest["close"] > previous_20_high and latest["volume_ratio"] > 1.5:
        return {
            "setup_type": "breakout",
            "reason": "Close above recent 20‑day high with high volume",
            "valid": True,
        }

    # 2️⃣ Pullback: close > ema20, ema20 > ema50, RSI between 45‑65
    if (
        latest["close"] > latest["ema20"]
        and latest["ema20"] > latest["ema50"]
        and 45 <= latest["rsi14"] <= 65
    ):
        return {
            "setup_type": "pullback",
            "reason": "Close above EMA20, EMA20 above EMA50, RSI in neutral zone",
            "valid": True,
        }

    # 3️⃣ Momentum: close > ema20 & ema50, RSI 50‑70, price_change_5d > 2%
    if (
        latest["close"] > latest["ema20"]
        and latest["close"] > latest["ema50"]
        and 50 <= latest["rsi14"] <= 70
        and latest["price_change_5d"] > 2
    ):
        return {
            "setup_type": "momentum",
            "reason": "Strong price above EMAs, RSI bullish, 5‑day gain > 2%",
            "valid": True,
        }

    # No matching pattern
    return {"setup_type": "none", "reason": "No setup conditions met", "valid": False}
