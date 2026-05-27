import pandas as pd

from src.scoring.setup_detector import detect_setup


def _base_rows():
    rows = []
    for i in range(20):
        rows.append(
            {
                "close": 100 + i * 0.1,
                "high": 101 + i * 0.1,
                "ema20": 95,
                "ema50": 90,
                "rsi14": 72,
                "volume_ratio": 1.0,
                "price_change_5d": 1.0,
            }
        )
    return rows


def test_detect_setup_breakout_uses_previous_high():
    rows = _base_rows()
    previous_high = max(row["high"] for row in rows)
    rows.append(
        {
            "close": previous_high + 1,
            "high": previous_high + 2,
            "ema20": 95,
            "ema50": 90,
            "rsi14": 72,
            "volume_ratio": 2.0,
            "price_change_5d": 1.0,
        }
    )

    result = detect_setup(pd.DataFrame(rows))

    assert result["valid"] is True
    assert result["setup_type"] == "breakout"


def test_detect_setup_accepts_mixed_case_columns():
    df = pd.DataFrame(
        [
            {
                "Close": 105,
                "High": 106,
                "EMA20": 100,
                "EMA50": 95,
                "RSI14": 55,
                "Volume_Ratio": 1.0,
                "Price_Change_5D": 1.0,
            }
        ]
    )

    result = detect_setup(df)

    assert result["valid"] is True
    assert result["setup_type"] == "pullback"
