import pandas as pd
from src.scoring.technical_indicators import add_indicators

def test_add_indicators_empty_dataframe_returns_empty():
    empty_df = pd.DataFrame()
    result = add_indicators(empty_df)
    # Should return a copy (still empty)
    assert result.empty
    assert isinstance(result, pd.DataFrame)
