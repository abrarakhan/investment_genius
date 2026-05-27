import pandas as pd

from src import scanner


def test_scan_symbols_deduplicates_and_combines_listed_on(monkeypatch):
    def fake_process_symbol(symbol, listed_on="NSE"):
        return {
            "symbol": symbol,
            "listed_on": listed_on,
            "setup_type": "momentum",
            "setup_valid": True,
            "risk_passed": True,
            "technical_score": 80,
            "document_score": 50,
            "document_reason": "",
            "fundamental_score": 70,
            "fundamental_reason": "",
            "final_score": 75,
            "entry": 100,
            "stop_loss": 95,
            "target_1": 110,
            "target_2": 115,
            "exit": 110,
            "swing_window": "5-10 trading days",
            "latest_close": 99,
            "avg_volume20": 200000,
            "risk_level": "Low",
            "invalidation_rule": "",
            "reason": [],
        }

    monkeypatch.setattr(scanner, "_process_symbol", fake_process_symbol)
    scan_input = pd.DataFrame(
        {
            "symbol": ["RELIANCE", "RELIANCE", "TCS"],
            "listed_on": ["NSE", "BSE", "BSE"],
        }
    )

    result = scanner.scan_symbols(scan_input, limit=20)

    assert result["symbol"].tolist() == ["RELIANCE", "TCS"]
    assert result.loc[result["symbol"] == "RELIANCE", "listed_on"].iloc[0] == "BSE/NSE"
    assert result.loc[result["symbol"] == "TCS", "listed_on"].iloc[0] == "BSE"


def test_scan_symbols_limit_can_return_top_20(monkeypatch):
    def fake_process_symbol(symbol, listed_on="NSE"):
        index = int(symbol.replace("SYM", ""))
        return {
            "symbol": symbol,
            "listed_on": listed_on,
            "setup_type": "momentum",
            "setup_valid": True,
            "risk_passed": True,
            "technical_score": 80,
            "document_score": 50,
            "document_reason": "",
            "fundamental_score": 70,
            "fundamental_reason": "",
            "final_score": index,
            "entry": 100,
            "stop_loss": 95,
            "target_1": 110,
            "target_2": 115,
            "exit": 110,
            "swing_window": "5-10 trading days",
            "latest_close": 99,
            "avg_volume20": 200000,
            "risk_level": "Low",
            "invalidation_rule": "",
            "reason": [],
        }

    monkeypatch.setattr(scanner, "_process_symbol", fake_process_symbol)
    symbols = [f"SYM{i}" for i in range(25)]

    result = scanner.scan_symbols(symbols, limit=20)

    assert len(result) == 20
    assert result.iloc[0]["symbol"] == "SYM24"
    assert result.iloc[-1]["symbol"] == "SYM5"


def test_scan_symbols_expands_batches_until_min_results(monkeypatch):
    processed = []

    def fake_process_symbol(symbol, listed_on="NSE"):
        processed.append(symbol)
        index = int(symbol.replace("SYM", ""))
        tradable = index >= 8
        return {
            "symbol": symbol,
            "listed_on": listed_on,
            "setup_type": "momentum" if tradable else "none",
            "setup_valid": tradable,
            "risk_passed": tradable,
            "technical_score": 80,
            "document_score": 50,
            "document_reason": "",
            "fundamental_score": 70,
            "fundamental_reason": "",
            "final_score": index,
            "entry": 100 if tradable else None,
            "stop_loss": 95 if tradable else None,
            "target_1": 110 if tradable else None,
            "target_2": 115 if tradable else None,
            "exit": 110 if tradable else None,
            "swing_window": "5-10 trading days",
            "latest_close": 99,
            "avg_volume20": 200000,
            "risk_level": "Low" if tradable else "High",
            "invalidation_rule": "",
            "reason": [],
        }

    monkeypatch.setattr(scanner, "_process_symbol", fake_process_symbol)
    symbols = [f"SYM{i:02d}" for i in range(25)]

    result = scanner.scan_symbols(symbols, limit=20, max_symbols=5, min_results=10)

    assert len(result) >= 10
    assert len(processed) == 20
    assert result.iloc[0]["symbol"] == "SYM19"
    assert result.iloc[-1]["symbol"] == "SYM08"
