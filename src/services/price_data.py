import logging
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

def _normalize_symbol(symbol: str) -> str:
    """Append the NSE suffix ``.NS`` if the symbol does not already contain it.

    Parameters
    ----------
    symbol: str
        Raw ticker symbol (e.g., ``RELIANCE``).
    Returns
    -------
    str
        Normalised ticker suitable for yfinance (e.g., ``RELIANCE.NS``).
    """
    symbol = symbol.strip().upper()
    if not symbol.endswith('.NS'):
        symbol = f"{symbol}.NS"
    return symbol


def get_price_history(symbol: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """Fetch historical price data for an NSE ticker using yfinance.

    Parameters
    ----------
    symbol: str
        Stock symbol (without the ``.NS`` suffix – it will be added automatically).
    period: str, optional
        Data period to download (default ``"6mo"``). Accepted by yfinance.
    interval: str, optional
        Data interval (default ``"1d"``). Accepted by yfinance.

    Returns
    -------
    pandas.DataFrame
        DataFrame containing columns ``date``, ``open``, ``high``, ``low``, ``close``, ``volume``.
        An empty DataFrame is returned if the request fails or no data is available.
    """
    norm_symbol = _normalize_symbol(symbol)
    try:
        ticker = yf.Ticker(norm_symbol)
        hist = ticker.history(period=period, interval=interval)
        if hist.empty:
            logger.warning("No price data returned for %s (period=%s, interval=%s)", norm_symbol, period, interval)
            return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"]).astype(object)
        # Reset index to have a column named 'date'
        hist = hist.reset_index()
        # yfinance uses column names: Open, High, Low, Close, Volume
        hist = hist.rename(columns={"Date": "date", "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
        # Keep only the needed columns (in case other columns like Dividends appear)
        needed = ["date", "open", "high", "low", "close", "volume"]
        hist = hist[needed]
        return hist
    except Exception as exc:
        logger.exception("Failed to fetch price history for %s: %s", norm_symbol, exc)
        # Return an empty DataFrame with the correct schema
        return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"]).astype(object)
