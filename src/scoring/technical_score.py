import logging
from typing import List, Dict
import pandas as pd

logger = logging.getLogger(__name__)


def calculate_technical_score(df: pd.DataFrame) -> Dict[str, object]:
    """Calculate a technical score (0‑100) based on a set of indicator rules.

    Expected columns (added by ``add_indicators``):
        - ``close``
        - ``ema20``
        - ``ema50``
        - ``rsi14``
        - ``volume_ratio``
        - ``price_change_5d``
    The function works safely with an empty or malformed DataFrame – it will
    return a score of 0 and a reason explaining the issue.

    Scoring rules (points total 100):
        * Price above EMA20 – 15 pts
        * Price above EMA50 – 15 pts
        * EMA20 above EMA50 – 15 pts
        * RSI between 50 and 70 – 15 pts
        * Volume ratio > 1.5 – 20 pts
        * 5‑day price change between 2% and 12% – 20 pts

    Returns
    -------
    dict
        ``{"technical_score": int, "technical_reasons": list[str]}``
    """
    reasons: List[str] = []
    score = 0

    if df.empty:
        logger.warning("Empty DataFrame supplied to calculate_technical_score")
        return {"technical_score": 0, "technical_reasons": ["No data provided"]}

    required = {"close", "ema20", "ema50", "rsi14", "volume_ratio", "price_change_5d"}
    missing = required - set(df.columns.str.lower())
    if missing:
        msg = f"Missing required columns for scoring: {missing}"
        logger.error(msg)
        return {"technical_score": 0, "technical_reasons": [msg]}

    # Use the most recent row (assumes chronological order)
    latest = df.iloc[-1]

    # 1. Price above EMA20
    if latest["close"] > latest["ema20"]:
        score += 15
        reasons.append("Close > EMA20 (+15)")
    else:
        reasons.append("Close <= EMA20 (+0)")

    # 2. Price above EMA50
    if latest["close"] > latest["ema50"]:
        score += 15
        reasons.append("Close > EMA50 (+15)")
    else:
        reasons.append("Close <= EMA50 (+0)")

    # 3. EMA20 above EMA50
    if latest["ema20"] > latest["ema50"]:
        score += 15
        reasons.append("EMA20 > EMA50 (+15)")
    else:
        reasons.append("EMA20 <= EMA50 (+0)")

    # 4. RSI between 50 and 70
    if 50 <= latest["rsi14"] <= 70:
        score += 15
        reasons.append("RSI 50‑70 (+15)")
    else:
        reasons.append("RSI outside 50‑70 (+0)")

    # 5. Volume ratio > 1.5
    if latest["volume_ratio"] > 1.5:
        score += 20
        reasons.append("Volume ratio > 1.5 (+20)")
    else:
        reasons.append("Volume ratio <= 1.5 (+0)")

    # 6. 5‑day price change between 2% and 12%
    pc = latest["price_change_5d"]
    if 2 <= pc <= 12:
        score += 20
        reasons.append("5‑day price change 2‑12% (+20)")
    else:
        reasons.append("5‑day price change outside 2‑12% (+0)")

    # Clamp score to max 100 (should already be bounded)
    score = min(int(round(score)), 100)

    return {"technical_score": score, "technical_reasons": reasons}
