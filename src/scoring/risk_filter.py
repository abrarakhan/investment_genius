import logging
from typing import List, Dict
import pandas as pd

logger = logging.getLogger(__name__)

def _assess_risk_level(reasons: List[str]) -> str:
    """Simple heuristic to map reasons to a risk level.
    - High risk if any reason mentions "high" or "above" critical thresholds.
    - Medium risk if there are reasons but none are classified as high.
    - Low risk if no reasons (i.e., data passes all checks).
    """
    if not reasons:
        return "Low"
    # If any reason indicates a severe condition, classify as High
    high_keywords = ["empty", "below 50", "low avg volume", "RSI above 75", "ATR above 8%"]
    if any(any(kw.lower() in r.lower() for kw in high_keywords) for r in reasons):
        return "High"
    return "Medium"

def apply_risk_filter(df: pd.DataFrame, min_avg_volume: int = 100_000) -> Dict:
    """Apply a simple risk filter to a price‑history DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame that must contain at least the following columns (case‑sensitive):
        ``close``, ``avg_volume20``, ``rsi14``, ``atr14``.
    min_avg_volume : int, optional
        Minimum average 20‑day volume to consider the instrument liquid enough.
        Default is 100 000.

    Returns
    -------
    dict
        ``{"passed": bool, "risk_level": str, "risk_reasons": list}``
        * ``passed`` – ``True`` if the instrument clears all filters.
        * ``risk_level`` – ``"Low"``, ``"Medium"`` or ``"High"`` based on
          the severity of the reasons.
        * ``risk_reasons`` – human‑readable list of why a filter failed.
    """
    reasons: List[str] = []
    # 1️⃣ Empty DataFrame check
    if df.empty:
        reasons.append("DataFrame is empty – cannot evaluate risk.")
        logger.warning("Risk filter rejected empty DataFrame.")
        return {"passed": False, "risk_level": _assess_risk_level(reasons), "risk_reasons": reasons}

    # Use the most recent row (assumes chronological order)
    latest = df.iloc[-1]

    # Helper safe getter
    def _safe_get(col: str):
        if col not in df.columns:
            raise KeyError(f"Required column '{col}' not found in DataFrame.")
        return latest[col]

    # 2️⃣ Close price check (must be >= 50)
    try:
        close_price = _safe_get("close")
        if close_price < 50:
            reasons.append(f"Latest close {close_price:.2f} below 50 – low price baseline.")
    except Exception as exc:
        logger.error("Missing 'close' column for risk filter: %s", exc)
        reasons.append("Missing 'close' column.")

    # 3️⃣ Average volume check
    try:
        avg_vol = _safe_get("avg_volume20")
        if avg_vol < min_avg_volume:
            reasons.append(f"Average 20‑day volume {avg_vol:.0f} below minimum {min_avg_volume}.")
    except Exception as exc:
        logger.error("Missing 'avg_volume20' column for risk filter: %s", exc)
        reasons.append("Missing 'avg_volume20' column.")

    # 4️⃣ RSI check (should not be overly over‑bought)
    try:
        rsi = _safe_get("rsi14")
        if rsi > 75:
            reasons.append(f"RSI {rsi:.1f} above 75 – over‑bought.")
    except Exception as exc:
        logger.error("Missing 'rsi14' column for risk filter: %s", exc)
        reasons.append("Missing 'rsi14' column.")

    # 5️⃣ ATR % check (ATR relative to price)
    try:
        atr = _safe_get("atr14")
        if close_price != 0:
            atr_pct = (atr / close_price) * 100
            if atr_pct > 8:
                reasons.append(f"ATR {atr_pct:.2f}% above 8% of close – high volatility.")
        else:
            reasons.append("Close price is zero, cannot compute ATR %.")
    except Exception as exc:
        logger.error("Missing 'atr14' column for risk filter: %s", exc)
        reasons.append("Missing 'atr14' column.")

    passed = len(reasons) == 0
    risk_level = _assess_risk_level(reasons)
    return {"passed": passed, "risk_level": risk_level, "risk_reasons": reasons}
