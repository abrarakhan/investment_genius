import pandas as pd
from src.scoring.trade_levels import calculate_trade_levels

def test_calculate_trade_levels_stop_loss_below_entry():
    # Create a simple DataFrame with required columns
    data = {
        "high": [110, 112, 115],
        "low": [100, 102, 103],
        "close": [108, 110, 112],
        "atr14": [2.0, 2.0, 2.0],
    }
    df = pd.DataFrame(data)
    result = calculate_trade_levels(df, "breakout")
    assert "entry" in result and "stop_loss" in result
    # Stop loss must be less than entry
    assert result["stop_loss"] < result["entry"]
