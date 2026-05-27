import pandas as pd
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

def load_nse_universe(path: str) -> pd.DataFrame:
    """Load the NSE equity universe from a CSV file.

    Parameters
    ----------
    path: str
        Path to the CSV file (e.g., ``data/nse_equity.csv``).

    Returns
    -------
    pd.DataFrame
        Cleaned DataFrame with columns ``symbol`` and ``company_name``.
    """
    try:
        csv_path = Path(path)
        if not csv_path.is_file():
            logger.error("NSE universe file not found: %s", path)
            raise FileNotFoundError(f"File not found: {path}")

        df = pd.read_csv(csv_path)
        required_cols = {"SYMBOL", "NAME OF COMPANY"}
        missing = required_cols - set(df.columns)
        if missing:
            logger.error("Missing required columns %s in %s", missing, path)
            raise ValueError(f"Missing required NSE universe columns: {sorted(missing)}")

        # Keep only EQ series if SERIES column exists
        if "SERIES" in df.columns:
            df = df[df["SERIES"] == "EQ"]

        # Drop duplicates based on SYMBOL
        df = df.drop_duplicates(subset="SYMBOL")

        # Build clean DataFrame
        clean = pd.DataFrame({
            "symbol": df["SYMBOL"].astype(str).str.strip(),
            "company_name": df["NAME OF COMPANY"].astype(str).str.strip()
        })
        return clean
    except Exception as e:
        logger.exception("Failed to load NSE universe: %s", e)
        raise
