import pytest
import pandas as pd
from pathlib import Path
from src.data.nse_universe import load_nse_universe

def test_load_nse_universe_loader(tmp_path: Path):
    # Create a temporary CSV with expected columns and data
    csv_content = "SYMBOL,NAME OF COMPANY,SERIES\nABC,Alpha Beta Corp,EQ\nXYZ,XYZ Ltd,EQ\n"
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(csv_content)
    df = load_nse_universe(str(csv_file))
    assert isinstance(df, pd.DataFrame)
    assert set(df.columns) == {"symbol", "company_name"}
    assert df.shape[0] == 2
    assert df.iloc[0]["symbol"] == "ABC"
    assert df.iloc[0]["company_name"] == "Alpha Beta Corp"
    assert df.iloc[1]["symbol"] == "XYZ"
    assert df.iloc[1]["company_name"] == "XYZ Ltd"
