import pandas as pd
import sqlite3

from src.data import database
from src.services.sector_classifier import classify_sector


def test_load_latest_scan_backfills_missing_listed_on(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["ABC", "ABC"],
                "company_name": ["ABC Ltd", "ABC Ltd"],
                "isin": ["INEABC", "INEABC"],
                "series": ["EQ", "A"],
                "scrip_code": [None, "500001"],
            }
        ),
        exchange="NSE",
        source="test",
    )
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["ABC"],
                "company_name": ["ABC Ltd"],
                "isin": ["INEABC"],
                "series": ["A"],
                "scrip_code": ["500001"],
            }
        ),
        exchange="BSE",
        source="test",
    )
    database.save_scan_results(pd.DataFrame({"symbol": ["ABC"], "reason": [[]]}), "scan")

    result = database.load_latest_scan()

    assert result.iloc[0]["listed_on"] == "BSE/NSE"


def test_backfill_scan_result_listings_updates_existing_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["XYZ"],
                "company_name": ["XYZ Ltd"],
                "isin": ["INEXYZ"],
                "series": ["EQ"],
                "scrip_code": [None],
            }
        ),
        exchange="NSE",
        source="test",
    )
    database.init_db()
    conn = sqlite3.connect(database.DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO scan_results (scan_name, scan_time, symbol, listed_on, reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("scan", "2026-05-27T00:00:00", "XYZ", "", "[]"),
        )
        conn.commit()
    finally:
        conn.close()

    updated = database.backfill_scan_result_listings()
    result = database.load_latest_scan()

    assert updated == 1
    assert result.iloc[0]["listed_on"] == "NSE"


def test_load_sectors_and_sector_stocks(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["BANKA", "TECHA", "MISC"],
                "company_name": ["Bank A", "Tech A", "Misc Ltd"],
                "isin": ["INEBANK", "INETECH", "INEMISC"],
                "sector": ["Financial Services", "Information Technology", None],
                "industry": ["Banks", "Software", None],
                "series": ["EQ", "EQ", "EQ"],
                "scrip_code": [None, None, None],
            }
        ),
        exchange="NSE",
        source="test",
    )
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["BANKB"],
                "company_name": ["Bank B"],
                "isin": ["INEBANKB"],
                "sector": ["Financial Services"],
                "industry": ["Banks"],
                "series": ["A"],
                "scrip_code": ["500001"],
            }
        ),
        exchange="BSE",
        source="test",
    )

    sectors = database.load_sectors()
    sector_counts = dict(zip(sectors["sector"], sectors["stock_count"]))
    financial_stocks = database.load_stocks_by_sector("Financial Services")

    assert sector_counts["Financial Services"] == 2
    assert sector_counts["Information Technology"] == 1
    assert sector_counts["Unclassified"] == 1
    assert financial_stocks["symbol"].tolist() == ["BANKA", "BANKB"]


def test_backfill_stock_sectors_infers_missing_sector(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "scanner.db"))
    database.upsert_stocks(
        pd.DataFrame(
            {
                "symbol": ["HDFCBANK", "INFY"],
                "company_name": ["HDFC Bank Limited", "Infosys Limited"],
                "isin": ["INEBANK", "INETECH"],
                "series": ["EQ", "EQ"],
                "scrip_code": [None, None],
            }
        ),
        exchange="NSE",
        source="test",
    )

    sectors = database.load_sectors()

    assert set(sectors["sector"]) >= {"Financial Services", "Information Technology"}


def test_classify_sector_uses_company_keywords():
    assert classify_sector("ABC", "ABC Pharma Limited") == "Pharmaceuticals & Healthcare"
    assert classify_sector("XYZ", "XYZ Cement Limited") == "Cement & Construction Materials"
