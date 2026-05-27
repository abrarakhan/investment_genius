import logging
from typing import Dict
import pandas as pd

logger = logging.getLogger(__name__)

def _get_recent_high(df: pd.DataFrame, window: int = 20) -> float:
    """Return the most recent rolling high over the given window.
    If the DataFrame is shorter than the window, use the maximum of all rows.
    """
    if df.empty:
        raise ValueError("DataFrame is empty")
    if len(df) < window:
        return df["high"].max()
    return df["high"].rolling(window).max().iloc[-1]

def _get_recent_low(df: pd.DataFrame, window: int = 10) -> float:
    """Return the most recent rolling low over the given window.
    Falls back to global minimum if not enough rows.
    """
    if df.empty:
        raise ValueError("DataFrame is empty")
    if len(df) < window:
        return df["low"].min()
    return df["low"].rolling(window).min().iloc[-1]

def calculate_trade_levels(df: pd.DataFrame, setup_type: str) -> Dict[str, object]:
    """Calculate entry, stop‑loss and target levels for a given setup.

    Parameters
    ----------
    df : pd.DataFrame
        Price history that must contain at least the columns ``high``, ``low``,
        ``close`` and ``atr14`` (added by ``add_indicators``).
    setup_type : str
        One of ``"breakout"``, ``"momentum"`` or ``"pullback"``.

    Returns
    -------
    dict
        ``{"entry": float, "stop_loss": float, "target_1": float,
        "target_2": float, "risk_reward": str}``
        All numeric values are rounded to two decimals. ``risk_reward`` is a
        human‑readable string like ``"R:2, R:3"`` representing the 2R and 3R targets.
    """
    try:
        if df.empty:
            logger.warning("Empty DataFrame supplied to calculate_trade_levels")
            return {}
        required = {"high", "low", "close", "atr14"}
        missing = required - set(df.columns)
        if missing:
            logger.error("Missing required columns for trade level calculation: %s", missing)
            return {}

        # ------------------------------------------------------------
        # Entry price based on setup type
        # ------------------------------------------------------------
        recent_20_high = _get_recent_high(df, window=20)
        recent_10_low = _get_recent_low(df, window=10)
        atr = df["atr14"].iloc[-1]

        if setup_type == "breakout":
            entry = recent_20_high * 1.005
            reason = "breakout"
        elif setup_type == "momentum":
            if len(df) < 2:
                # fallback to recent high if we cannot access previous day
                prev_high = recent_20_high
            else:
                prev_high = df["high"].iloc[-2]
            entry = prev_high * 1.003
            reason = "momentum"
        elif setup_type == "pullback":
            entry = df["close"].iloc[-1]
            reason = "pullback"
        else:
            logger.warning("Unsupported setup_type '%s' supplied", setup_type)
            return {}

        # ------------------------------------------------------------
        # Stop‑loss – use the higher (less risky) of the two calculations
        # ------------------------------------------------------------
        stop_a = entry - 1.5 * atr
        stop_b = recent_10_low * 0.995
        stop_loss = max(stop_a, stop_b)
        # Ensure stop is below entry; if not, bring it just below entry
        if stop_loss >= entry:
            stop_loss = entry * 0.99

        # ------------------------------------------------------------
        # Risk‑Reward calculations
        # ------------------------------------------------------------
        r = entry - stop_loss
        target_1 = entry + 2 * r
        target_2 = entry + 3 * r
        risk_reward = f"R:2, R:3"

        result = {
            "entry": round(entry, 2),
            "stop_loss": round(stop_loss, 2),
            "target_1": round(target_1, 2),
            "target_2": round(target_2, 2),
            "risk_reward": risk_reward,
        }
        logger.info(
            "Calculated trade levels for %s – entry=%s, SL=%s, T1=%s, T2=%s",
            reason,
            result["entry"],
            result["stop_loss"],
            result["target_1"],
            result["target_2"],
        )
        return result
    except Exception as exc:
        logger.exception("Error calculating trade levels: %s", exc)
        return {}
