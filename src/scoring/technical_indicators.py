import pandas as pd
import logging
from ta.trend import EMAIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

logger = logging.getLogger(__name__)


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add common technical indicators to a price DataFrame.

    Parameters
    ----------
    df: pd.DataFrame
        Must contain at least the columns ``open``, ``high``, ``low``, ``close``, ``volume``.
        The index can be either a ``date`` column or a DateTimeIndex.

    Returns
    -------
    pd.DataFrame
        The original DataFrame with additional indicator columns:
        - ``ema20`` – 20‑day exponential moving average of ``close``
        - ``ema50`` – 50‑day exponential moving average of ``close``
        - ``rsi14`` – 14‑day Relative Strength Index
        - ``avg_volume20`` – 20‑day rolling mean of ``volume``
        - ``atr14`` – 14‑day Average True Range
        - ``volume_ratio`` – ``volume`` / ``avg_volume20``
        - ``price_change_5d`` – 5‑day percent change of ``close``

    The function safely handles an empty DataFrame by returning it unchanged.
    """
    if df.empty:
        logger.info("add_indicators called with an empty DataFrame – returning unchanged.")
        return df.copy()

    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(df.columns.str.lower())
    if missing:
        logger.error("DataFrame missing required columns for indicators: %s", missing)
        raise ValueError(f"Missing required columns for indicators: {missing}")

    # Ensure column names are in lower case for consistency
    df = df.copy()
    df.columns = [c.lower() for c in df.columns]

    # EMA 20 and EMA 50
    try:
        df["ema20"] = EMAIndicator(close=df["close"], window=20, fillna=True).ema_indicator()
        df["ema50"] = EMAIndicator(close=df["close"], window=50, fillna=True).ema_indicator()
    except Exception as exc:
        logger.exception("Failed to compute EMA indicators: %s", exc)
        df["ema20"] = pd.NA
        df["ema50"] = pd.NA

    # RSI 14
    try:
        df["rsi14"] = RSIIndicator(close=df["close"], window=14, fillna=True).rsi()
    except Exception as exc:
        logger.exception("Failed to compute RSI: %s", exc)
        df["rsi14"] = pd.NA

    # Average volume over last 20 periods
    try:
        df["avg_volume20"] = df["volume"].rolling(window=20, min_periods=1).mean()
    except Exception as exc:
        logger.exception("Failed to compute avg_volume20: %s", exc)
        df["avg_volume20"] = pd.NA

    # ATR 14
    try:
        atr = AverageTrueRange(high=df["high"], low=df["low"], close=df["close"], window=14, fillna=True)
        df["atr14"] = atr.average_true_range()
    except Exception as exc:
        logger.exception("Failed to compute ATR: %s", exc)
        df["atr14"] = pd.NA

    # Volume ratio
    try:
        df["volume_ratio"] = df["volume"] / df["avg_volume20"]
    except Exception as exc:
        logger.exception("Failed to compute volume_ratio: %s", exc)
        df["volume_ratio"] = pd.NA

    # 5‑day price change percentage based on close price
    try:
        df["price_change_5d"] = df["close"].pct_change(periods=5) * 100
    except Exception as exc:
        logger.exception("Failed to compute price_change_5d: %s", exc)
        df["price_change_5d"] = pd.NA

    return df
