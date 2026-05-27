import pandas as pd

from src.data import database


def test_save_scan_results_does_not_mutate_input_dataframe(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    df = pd.DataFrame({"symbol": ["ABC"], "reason": [["sample reason"]]})
    original_columns = list(df.columns)

    database.save_scan_results(df, "test_scan")

    assert list(df.columns) == original_columns


def test_load_latest_scan_parses_json_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    df = pd.DataFrame({"symbol": ["ABC"], "reason": [["sample reason"]]})

    database.save_scan_results(df, "test_scan")
    result = database.load_latest_scan()

    assert result.iloc[0]["reason"] == ["sample reason"]
