# src/scanner.py
"""Core scanning pipeline for SwingSage.

This module loads price data, enriches it with technical indicators, applies a
risk filter, detects a swing‑trade setup, scores the technical side, scores any
recent corporate filings, calculates a fundamental score, applies invalidation
rules, calculates trade levels, and finally produces a ranked DataFrame of
candidates.
"""

import logging
from typing import Dict, Optional, Union
import pandas as pd

# Local imports – adjust import paths as needed
from src.services.price_data import get_price_history
from src.services.filings_service import get_recent_filings
from src.scoring.technical_indicators import add_indicators
from src.scoring.risk_filter import apply_risk_filter
from src.scoring.setup_detector import detect_setup
from src.scoring.technical_score import calculate_technical_score
from src.scoring.trade_levels import calculate_trade_levels
from src.scoring.document_score import calculate_document_score
from src.scoring.fundamental_score import calculate_fundamental_score
from src.data.database import save_corporate_documents

logger = logging.getLogger(__name__)


def _process_symbol(symbol: str, listed_on: str = "NSE") -> Dict[str, object]:
    """Run the full analysis pipeline for a single ticker.

    Returns a dictionary containing the fields required for the final DataFrame.
    Missing data is represented by ``None`` where appropriate.
    """
    # ------------------------------------------------------------------
    # 1️⃣ Fetch price history
    # ------------------------------------------------------------------
    try:
        price_df = get_price_history(symbol)
        if price_df.empty:
            logger.warning("No price data for %s", symbol)
            return _empty_result(symbol, "Empty price history", listed_on)
    except Exception as exc:
        logger.exception("Error fetching price for %s", symbol)
        return _empty_result(symbol, f"Exception fetching data: {exc}", listed_on)

    # ------------------------------------------------------------------
    # 2️⃣ Add technical indicators
    # ------------------------------------------------------------------
    try:
        df = add_indicators(price_df)
    except Exception as exc:
        logger.exception("Failed to add indicators for %s", symbol)
        return _empty_result(symbol, f"Indicator error: {exc}", listed_on)

    # ------------------------------------------------------------------
    # 3️⃣ Risk filter
    # ------------------------------------------------------------------
    risk_res = apply_risk_filter(df)
    risk_passed = risk_res.get("passed", False)
    risk_level = risk_res.get("risk_level", "High")
    risk_reasons = risk_res.get("risk_reasons", [])

    # ------------------------------------------------------------------
    # 4️⃣ Setup detection
    # ------------------------------------------------------------------
    setup_res = detect_setup(df)
    setup_valid = setup_res.get("valid", False)
    setup_type = setup_res.get("setup_type", "none") if setup_valid else "none"
    setup_reason = setup_res.get("reason", "")

    # ------------------------------------------------------------------
    # 5️⃣ Technical score
    # ------------------------------------------------------------------
    tech_res = calculate_technical_score(df)
    technical_score = tech_res.get("technical_score", 0)
    technical_reasons = tech_res.get("technical_reasons", [])

    # ------------------------------------------------------------------
    # 6️⃣ Document score (filings)
    # ------------------------------------------------------------------
    filings = get_recent_filings(symbol)
    save_corporate_documents(symbol, filings, exchange="NSE")
    doc_res = calculate_document_score(filings)
    document_score = doc_res.get("document_score", 50)
    document_reasons = doc_res.get("document_reasons", [])

    # ------------------------------------------------------------------
    # 7️⃣ Fundamental score
    # ------------------------------------------------------------------
    fund_res = calculate_fundamental_score(symbol)
    fundamental_score = fund_res.get("fundamental_score", 50)
    fundamental_reasons = fund_res.get("fundamental_reasons", [])

    # ------------------------------------------------------------------
    # 8️⃣ Trade levels – only if a valid setup *and* risk passed
    # ------------------------------------------------------------------
    entry = stop_loss = target_1 = target_2 = None
    if setup_valid and risk_passed:
        trade_res = calculate_trade_levels(df, setup_type)
        entry = trade_res.get("entry")
        stop_loss = trade_res.get("stop_loss")
        target_1 = trade_res.get("target_1")
        target_2 = trade_res.get("target_2")
    else:
        logger.info(
            "Skipping trade level calculation for %s (setup_valid=%s, risk_passed=%s)",
            symbol,
            setup_valid,
            risk_passed,
        )

    # ------------------------------------------------------------------
    # 9️⃣ Invalidation rule detection
    # ------------------------------------------------------------------
    invalidation_rule = ""
    # Helper to get latest close price safely
    latest_close = df["close"].iloc[-1] if "close" in df.columns else None
    avg_volume20 = df["avg_volume20"].iloc[-1] if "avg_volume20" in df.columns else None
    if setup_type == "breakout":
        # recent 20‑day high as breakout level
        breakout_level = df["high"].rolling(20).max().iloc[-1]
        if latest_close is not None and breakout_level is not None and latest_close < breakout_level:
            invalidation_rule = "Breakout avoided: close below breakout level"
    elif setup_type == "pullback":
        ema20 = df.get("ema20")
        if latest_close is not None and ema20 is not None:
            ema20_val = ema20.iloc[-1]
            if latest_close < ema20_val:
                invalidation_rule = "Pullback avoided: close below EMA20 (support)"
    elif setup_type == "momentum":
        # Compare last close with previous day low
        if len(df) >= 2:
            prev_low = df["low"].iloc[-2]
            if latest_close is not None and prev_low is not None and latest_close < prev_low:
                invalidation_rule = "Momentum avoided: next candle close below previous day low"

    # ------------------------------------------------------------------
    # 🔟 Combine reasons for output
    # ------------------------------------------------------------------
    all_reasons = []
    if not risk_passed:
        all_reasons.extend(risk_reasons)
    if not setup_valid:
        all_reasons.append(setup_reason or "No setup detected")
    if technical_reasons:
        all_reasons.extend(technical_reasons)
    if document_reasons:
        all_reasons.extend(document_reasons)
    if fundamental_reasons:
        all_reasons.extend(fundamental_reasons)
    if invalidation_rule:
        all_reasons.append(invalidation_rule)

    # ------------------------------------------------------------------
    # Composite final score tuned for 5-10 day swing trading:
    # technical trend and risk get priority, fundamentals/documents decide quality.
    # ------------------------------------------------------------------
    final_score = round(
        technical_score * 0.45 + fundamental_score * 0.35 + document_score * 0.20, 2
    )

    return {
        "symbol": symbol,
        "listed_on": listed_on,
        "setup_type": setup_type,
        "setup_valid": setup_valid,
        "risk_passed": risk_passed,
        "technical_score": technical_score,
        "document_score": document_score,
        "document_reason": "; ".join(document_reasons) if document_reasons else "",
        "fundamental_score": fundamental_score,
        "fundamental_reason": "; ".join(fundamental_reasons) if fundamental_reasons else "",
        "final_score": final_score,
        "entry": entry,
        "stop_loss": stop_loss,
        "target_1": target_1,
        "target_2": target_2,
        "exit": target_1,
        "swing_window": "5-10 trading days",
        "latest_close": latest_close,
        "avg_volume20": avg_volume20,
        "risk_level": risk_level,
        "invalidation_rule": invalidation_rule,
        "reason": all_reasons,
    }


def _empty_result(symbol: str, reason: str, listed_on: str = "NSE") -> Dict[str, object]:
    """Helper to create a minimal result row when processing fails."""
    return {
        "symbol": symbol,
        "listed_on": listed_on,
        "setup_type": "none",
        "setup_valid": False,
        "risk_passed": False,
        "technical_score": 0,
        "document_score": 0,
        "document_reason": "",
        "fundamental_score": 0,
        "fundamental_reason": "",
        "final_score": 0,
        "entry": None,
        "stop_loss": None,
        "target_1": None,
        "target_2": None,
        "exit": None,
        "swing_window": "5-10 trading days",
        "latest_close": None,
        "avg_volume20": None,
        "risk_level": "High",
        "invalidation_rule": "",
        "reason": [reason],
    }


def scan_symbols(
    symbols: Union[list[str], pd.DataFrame],
    limit: int = 10,
    max_symbols: Optional[int] = None,
    tradable_only: bool = True,
    min_results: Optional[int] = None,
) -> pd.DataFrame:
    """Scan a list of symbols and return a ranked DataFrame of results.

    Parameters
    ----------
    symbols : list[str]
        Ticker symbols to analyse.
    limit : int, optional
        Number of top results to return (default 10).
    max_symbols : int or None, optional
        Optional cap for development batches. ``None`` scans the full supplied list.
    tradable_only : bool, optional
        When True, return only rows with valid setup, passed risk filter, and levels.
    min_results : int or None, optional
        When set with ``tradable_only=True``, keep scanning beyond ``max_symbols``
        until at least this many tradable rows are found or the input is exhausted.

    Returns
    -------
    pandas.DataFrame
        Columns: rank, symbol, setup_type, technical_score, document_score,
        document_reason, fundamental_score, fundamental_reason, final_score,
        entry, stop_loss, target_1, target_2, risk_level, invalidation_rule,
        reason. Sorted by ``final_score`` descending.
    """
    if isinstance(symbols, pd.DataFrame):
        input_df = symbols.copy()
        if "symbol" not in input_df.columns:
            raise ValueError("symbols DataFrame must include a 'symbol' column")
        if "listed_on" not in input_df.columns:
            if "exchange" in input_df.columns:
                input_df["listed_on"] = input_df["exchange"]
            else:
                input_df["listed_on"] = "NSE"
        input_df = input_df[["symbol", "listed_on"]].dropna(subset=["symbol"])
    else:
        input_df = pd.DataFrame({"symbol": symbols, "listed_on": "NSE"})

    if not input_df.empty:
        input_df["symbol"] = input_df["symbol"].astype(str).str.strip().str.upper()
        input_df["listed_on"] = input_df["listed_on"].astype(str).str.strip().str.upper()
        input_df = (
            input_df.groupby("symbol", as_index=False)["listed_on"]
            .apply(lambda values: "/".join(sorted(set(values))))
            .reset_index(drop=True)
        )

    min_results = limit if min_results is None else min_results
    if max_symbols:
        initial_count = min(max_symbols, len(input_df))
        target_batch_size = max_symbols
    else:
        initial_count = len(input_df)
        target_batch_size = len(input_df)
    logger.info(
        "Scanning up to %d symbols (original request: %d, cap=%s, min_results=%s)",
        initial_count,
        len(input_df),
        max_symbols,
        min_results,
    )

    rows = []
    processed = 0
    for _, row in input_df.iterrows():
        if max_symbols and processed >= target_batch_size:
            current_df = pd.DataFrame(rows)
            if not tradable_only or current_df.empty:
                break
            current_df = current_df[
                current_df["setup_valid"].eq(True)
                & current_df["risk_passed"].eq(True)
                & current_df["entry"].notna()
                & current_df["stop_loss"].notna()
            ]
            if len(current_df) >= min_results:
                break
            target_batch_size += max_symbols

        sym = row["symbol"]
        listed_on = row["listed_on"]
        try:
            rows.append(_process_symbol(sym, listed_on=listed_on))
        except Exception as exc:
            logger.exception("Unexpected error processing %s", sym)
            rows.append(_empty_result(sym, f"Unhandled exception: {exc}", listed_on=listed_on))
        processed += 1

    result_df = pd.DataFrame(rows)
    if tradable_only and not result_df.empty:
        result_df = result_df[
            result_df["setup_valid"].eq(True)
            & result_df["risk_passed"].eq(True)
            & result_df["entry"].notna()
            & result_df["stop_loss"].notna()
        ]
    # Ensure numeric sorting works – fill NaNs for missing scores
    result_df["final_score"] = pd.to_numeric(result_df["final_score"], errors="coerce").fillna(0)
    result_df = result_df.sort_values(by="final_score", ascending=False).reset_index(drop=True)
    # Add rank (1‑based)
    result_df.insert(0, "rank", result_df.index + 1)
    # Limit rows to requested top‑N
    result_df = result_df.head(limit)
    return result_df
