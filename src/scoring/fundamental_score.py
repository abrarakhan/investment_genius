import logging
from typing import Any

import yfinance as yf

logger = logging.getLogger(__name__)


def calculate_fundamental_score(symbol: str) -> dict:
    """Calculate a fundamentals score using yfinance company metrics.

    This is intentionally conservative: missing data stays neutral, while
    positive profitability/growth/leverage signals add points.
    """
    ticker_symbol = symbol if symbol.upper().endswith(".NS") else f"{symbol.upper()}.NS"
    try:
        info = yf.Ticker(ticker_symbol).info or {}
    except Exception as exc:
        logger.exception("Failed to fetch fundamentals for %s", ticker_symbol)
        return {"fundamental_score": 50, "fundamental_reasons": [f"Fundamental fetch failed: {exc}"]}

    score = 50
    reasons: list[str] = []

    def metric(name: str) -> Any:
        return info.get(name)

    revenue_growth = metric("revenueGrowth")
    earnings_growth = metric("earningsGrowth")
    debt_to_equity = metric("debtToEquity")
    roe = metric("returnOnEquity")
    profit_margin = metric("profitMargins")
    current_ratio = metric("currentRatio")

    if revenue_growth is not None:
        if revenue_growth > 0.08:
            score += 12
            reasons.append("Revenue growth above 8%")
        elif revenue_growth < 0:
            score -= 10
            reasons.append("Revenue growth negative")

    if earnings_growth is not None:
        if earnings_growth > 0.08:
            score += 14
            reasons.append("Earnings growth above 8%")
        elif earnings_growth < 0:
            score -= 12
            reasons.append("Earnings growth negative")

    if debt_to_equity is not None:
        if debt_to_equity < 75:
            score += 8
            reasons.append("Debt-to-equity is manageable")
        elif debt_to_equity > 150:
            score -= 10
            reasons.append("Debt-to-equity is elevated")

    if roe is not None:
        if roe > 0.12:
            score += 10
            reasons.append("ROE above 12%")
        elif roe < 0.05:
            score -= 6
            reasons.append("ROE below 5%")

    if profit_margin is not None:
        if profit_margin > 0.08:
            score += 8
            reasons.append("Profit margin above 8%")
        elif profit_margin < 0:
            score -= 10
            reasons.append("Profit margin negative")

    if current_ratio is not None:
        if current_ratio > 1:
            score += 4
            reasons.append("Current ratio above 1")
        elif current_ratio < 0.75:
            score -= 4
            reasons.append("Current ratio below 0.75")

    if not reasons:
        reasons.append("Limited fundamental data; neutral score retained")

    return {
        "fundamental_score": max(0, min(100, int(round(score)))),
        "fundamental_reasons": reasons,
    }
