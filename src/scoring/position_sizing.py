import logging
from math import floor
from typing import Dict

logger = logging.getLogger(__name__)

def calculate_quantity(capital: float, risk_per_trade_pct: float, entry: float, stop_loss: float) -> Dict[str, float]:
    """Calculate position size based on capital and risk per trade.

    Args:
        capital: Total capital available for trading.
        risk_per_trade_pct: Percentage of capital to risk per trade (e.g., 1.0 for 1%).
        entry: Entry price of the trade.
        stop_loss: Stop‑loss price of the trade.

    Returns:
        dict with keys:
            - "quantity": Number of shares (floored to whole number).
            - "risk_amount": Monetary amount risked (capital * pct / 100).
            - "risk_per_share": Risk per share (entry - stop_loss).
    """
    try:
        if entry <= stop_loss:
            logger.warning("Entry price is not greater than stop loss; cannot compute quantity.")
            return {"quantity": 0, "risk_amount": 0.0, "risk_per_share": 0.0}
        risk_amount = capital * risk_per_trade_pct / 100.0
        risk_per_share = entry - stop_loss
        if risk_per_share <= 0:
            logger.error("Invalid risk per share calculated.")
            return {"quantity": 0, "risk_amount": risk_amount, "risk_per_share": risk_per_share}
        quantity = floor(risk_amount / risk_per_share)
        return {"quantity": quantity, "risk_amount": risk_amount, "risk_per_share": risk_per_share}
    except Exception as e:
        logger.exception("Error in calculate_quantity: %s", e)
        return {"quantity": 0, "risk_amount": 0.0, "risk_per_share": 0.0}
