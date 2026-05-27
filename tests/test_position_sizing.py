import pytest
from src.scoring.position_sizing import calculate_quantity


def test_calculate_quantity_basic():
    capital = 10000
    risk_pct = 1  # 1%
    entry = 50.0
    stop_loss = 48.0
    result = calculate_quantity(capital, risk_pct, entry, stop_loss)
    # Expected calculations
    expected_risk_amount = capital * risk_pct / 100.0  # 100.0
    expected_risk_per_share = entry - stop_loss  # 2.0
    expected_quantity = int(expected_risk_amount // expected_risk_per_share)  # floor division 50
    assert result["risk_amount"] == expected_risk_amount
    assert result["risk_per_share"] == expected_risk_per_share
    assert result["quantity"] == expected_quantity


def test_calculate_quantity_invalid_entry_not_greater_than_stop():
    # Entry price not greater than stop loss should yield zero quantity
    result = calculate_quantity(1000, 1, 10, 12)
    assert result["quantity"] == 0
    assert result["risk_amount"] == 0.0
    assert result["risk_per_share"] == 0.0
