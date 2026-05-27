import os
import pandas as pd

from src.data.nse_universe import load_nse_universe

def test_load_nse_universe_returns_dataframe():
    # Path to the sample CSV relative to the repository root
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "sample_nse_equity.csv")
    df = load_nse_universe(csv_path)
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert set(["symbol", "company_name"]).issubset(df.columns)
