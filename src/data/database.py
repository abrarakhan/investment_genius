# src/data/database.py
"""Database utilities for persisting scan results.

Uses a local SQLite file (data/scanner.db). The table `scan_results` stores each symbol's
scan output along with metadata about the scan run.
"""

import os
import sqlite3
import json
from datetime import datetime
from typing import Optional
import pandas as pd
import logging

from src.services.sector_classifier import classify_sector

# Configure logger for this module
logger = logging.getLogger(__name__)

# Determine the path to the SQLite database file (placed under the project's data directory)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "scanner.db")


def _ensure_db_dir() -> None:
    """Make sure the directory for the DB exists."""
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        logger.info("Created directory for SQLite DB at %s", db_dir)


def init_db() -> None:
    """Initialise the SQLite database and create the `scan_results` table if missing.

    The table schema matches the columns produced by ``src.scanner``:
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scan_name TEXT NOT NULL,
        scan_time TEXT NOT NULL,
        symbol TEXT,
        setup_type TEXT,
        final_score REAL,
        entry REAL,
        stop_loss REAL,
        target_1 REAL,
        target_2 REAL,
        risk_level TEXT,
        reason TEXT
    """
    _ensure_db_dir()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_name TEXT NOT NULL,
                scan_time TEXT NOT NULL,
                symbol TEXT,
                listed_on TEXT,
                setup_type TEXT,
                final_score REAL,
                entry REAL,
                stop_loss REAL,
                target_1 REAL,
                target_2 REAL,
                exit REAL,
                latest_close REAL,
                avg_volume20 REAL,
                technical_score REAL,
                document_score REAL,
                fundamental_score REAL,
                swing_window TEXT,
                risk_level TEXT,
                reason TEXT
            )
            """
        )
        existing_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(scan_results)").fetchall()
        }
        for col_name, col_type in {
            "exit": "REAL",
            "listed_on": "TEXT",
            "latest_close": "REAL",
            "avg_volume20": "REAL",
            "technical_score": "REAL",
            "document_score": "REAL",
            "fundamental_score": "REAL",
            "swing_window": "TEXT",
        }.items():
            if col_name not in existing_cols:
                conn.execute(f"ALTER TABLE scan_results ADD COLUMN {col_name} {col_type}")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS stocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exchange TEXT NOT NULL,
                symbol TEXT NOT NULL,
                company_name TEXT,
                isin TEXT,
                sector TEXT,
                industry TEXT,
                series TEXT,
                scrip_code TEXT,
                source TEXT,
                updated_at TEXT NOT NULL,
                UNIQUE(exchange, symbol)
            )
            """
        )
        stock_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(stocks)").fetchall()
        }
        for col_name in ("sector", "industry"):
            if col_name not in stock_cols:
                conn.execute(f"ALTER TABLE stocks ADD COLUMN {col_name} TEXT")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS corporate_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exchange TEXT NOT NULL,
                symbol TEXT NOT NULL,
                title TEXT,
                category TEXT,
                published_at TEXT,
                link TEXT,
                text TEXT,
                fetched_at TEXT NOT NULL,
                UNIQUE(exchange, symbol, title, published_at)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_name TEXT NOT NULL,
                exchange TEXT NOT NULL,
                requested_symbols INTEGER NOT NULL,
                processed_symbols INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                notes TEXT
            )
            """
        )
        conn.commit()
        logger.info("SQLite database initialised at %s", DB_PATH)
    finally:
        conn.close()


def upsert_stocks(df: pd.DataFrame, exchange: str, source: str) -> int:
    """Insert or update listed stocks for one exchange."""
    if df.empty:
        return 0

    init_db()
    now_iso = datetime.utcnow().isoformat()
    records = []
    for _, row in df.iterrows():
        symbol = str(row.get("symbol", "")).strip().upper()
        if not symbol:
            continue
        records.append(
            (
                exchange.upper(),
                symbol,
                row.get("company_name"),
                row.get("isin"),
                row.get("sector")
                or classify_sector(symbol, row.get("company_name"), row.get("industry")),
                row.get("industry"),
                row.get("series"),
                row.get("scrip_code"),
                source,
                now_iso,
            )
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executemany(
            """
            INSERT INTO stocks (
                exchange, symbol, company_name, isin, sector, industry, series, scrip_code, source, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(exchange, symbol) DO UPDATE SET
                company_name=excluded.company_name,
                isin=excluded.isin,
                sector=excluded.sector,
                industry=excluded.industry,
                series=excluded.series,
                scrip_code=excluded.scrip_code,
                source=excluded.source,
                updated_at=excluded.updated_at
            """,
            records,
        )
        conn.commit()
        return len(records)
    finally:
        conn.close()


def load_stocks(exchange: str = "NSE", limit: Optional[int] = None) -> pd.DataFrame:
    """Load locally stored stock universe for an exchange."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        query = """
            SELECT exchange, symbol, company_name, isin, sector, industry, series, scrip_code, updated_at
            FROM stocks
            WHERE exchange = ?
            ORDER BY symbol
        """
        params: list[object] = [exchange.upper()]
        if limit is not None and limit > 0:
            query += " LIMIT ?"
            params.append(limit)
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


def backfill_stock_sectors() -> int:
    """Infer broad sectors for existing stock rows missing sector metadata."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute(
            """
            SELECT id, symbol, company_name, industry, sector
            FROM stocks
            WHERE sector IS NULL OR sector = '' OR sector = 'Unclassified'
            """
        ).fetchall()
        updates = []
        for row_id, symbol, company_name, industry, current_sector in rows:
            inferred_sector = classify_sector(symbol, company_name, industry)
            if inferred_sector != (current_sector or ""):
                updates.append((inferred_sector, row_id))
        if updates:
            conn.executemany("UPDATE stocks SET sector = ? WHERE id = ?", updates)
            conn.commit()
        return len(updates)
    finally:
        conn.close()


def load_sectors(exchange: Optional[str] = None) -> pd.DataFrame:
    """Return sector summary counts from the local stock universe."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        where = ""
        params: list[object] = []
        if exchange:
            where = "WHERE exchange = ?"
            params.append(exchange.upper())
        return pd.read_sql_query(
            f"""
            SELECT
                COALESCE(NULLIF(sector, ''), NULLIF(industry, ''), 'Unclassified') AS sector,
                COUNT(*) AS stock_count,
                GROUP_CONCAT(DISTINCT exchange) AS exchanges
            FROM stocks
            {where}
            GROUP BY COALESCE(NULLIF(sector, ''), NULLIF(industry, ''), 'Unclassified')
            ORDER BY sector
            """,
            conn,
            params=params,
        )
    finally:
        conn.close()


def load_stocks_by_sector(sector: str, exchange: Optional[str] = None) -> pd.DataFrame:
    """Load stored stocks for a sector label."""
    init_db()
    sector_label = sector.strip() or "Unclassified"
    params: list[object] = [sector_label]
    exchange_clause = ""
    if exchange:
        exchange_clause = "AND exchange = ?"
        params.append(exchange.upper())

    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(
            f"""
            SELECT exchange, symbol, company_name, isin, sector, industry, series, scrip_code, updated_at
            FROM stocks
            WHERE COALESCE(NULLIF(sector, ''), NULLIF(industry, ''), 'Unclassified') = ?
            {exchange_clause}
            ORDER BY symbol
            """,
            conn,
            params=params,
        )
    finally:
        conn.close()


def count_stocks(exchange: Optional[str] = None) -> int:
    """Count locally stored stocks."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        if exchange:
            cur = conn.execute("SELECT COUNT(*) FROM stocks WHERE exchange = ?", (exchange.upper(),))
        else:
            cur = conn.execute("SELECT COUNT(*) FROM stocks")
        return int(cur.fetchone()[0])
    finally:
        conn.close()


def get_listed_on_map(symbols: list[str]) -> dict[str, str]:
    """Return exchange listing labels for symbols from the local stock universe."""
    clean_symbols = sorted({str(symbol).strip().upper() for symbol in symbols if str(symbol).strip()})
    if not clean_symbols:
        return {}

    init_db()
    placeholders = ",".join("?" for _ in clean_symbols)
    conn = sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute(
            f"""
            SELECT symbol, exchange
            FROM stocks
            WHERE symbol IN ({placeholders})
            ORDER BY exchange
            """,
            clean_symbols,
        ).fetchall()
    finally:
        conn.close()

    listings: dict[str, list[str]] = {}
    for symbol, exchange in rows:
        listings.setdefault(symbol, []).append(exchange)
    return {
        symbol: "/".join(sorted(set(exchanges)))
        for symbol, exchanges in listings.items()
    }


def backfill_scan_result_listings() -> int:
    """Backfill missing scan_results.listed_on from stored exchange universe."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT symbol
            FROM scan_results
            WHERE listed_on IS NULL OR listed_on = ''
            """
        ).fetchall()
        symbols = [row[0] for row in rows]
        listing_map = get_listed_on_map(symbols)
        updated = 0
        for symbol, listed_on in listing_map.items():
            cur = conn.execute(
                """
                UPDATE scan_results
                SET listed_on = ?
                WHERE symbol = ? AND (listed_on IS NULL OR listed_on = '')
                """,
                (listed_on, symbol),
            )
            updated += cur.rowcount
        conn.commit()
        return updated
    finally:
        conn.close()


def save_corporate_documents(symbol: str, documents: list[dict], exchange: str = "NSE") -> int:
    """Persist fetched corporate documents/announcements."""
    if not documents:
        return 0

    init_db()
    now_iso = datetime.utcnow().isoformat()
    records = []
    for doc in documents:
        records.append(
            (
                exchange.upper(),
                symbol.upper(),
                doc.get("title"),
                doc.get("category"),
                doc.get("date") or doc.get("published_at"),
                doc.get("link"),
                doc.get("text"),
                now_iso,
            )
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executemany(
            """
            INSERT OR IGNORE INTO corporate_documents (
                exchange, symbol, title, category, published_at, link, text, fetched_at
            ) VALUES (?,?,?,?,?,?,?,?)
            """,
            records,
        )
        conn.commit()
        return len(records)
    finally:
        conn.close()


def save_scan_batch(
    scan_name: str,
    exchange: str,
    requested_symbols: int,
    processed_symbols: int,
    notes: str = "",
) -> None:
    """Store summary metadata for a scan batch."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO scan_batches (
                scan_name, exchange, requested_symbols, processed_symbols, created_at, notes
            ) VALUES (?,?,?,?,?,?)
            """,
            (
                scan_name,
                exchange.upper(),
                requested_symbols,
                processed_symbols,
                datetime.utcnow().isoformat(),
                notes,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def save_scan_results(df: pd.DataFrame, scan_name: str) -> None:
    """Persist a scan DataFrame to the SQLite database.

    Parameters
    ----------
    df : pandas.DataFrame
        The DataFrame returned by ``src.scanner.scan_symbols``. Expected columns
        include at least: ``symbol``, ``setup_type``, ``final_score``, ``entry``,
        ``stop_loss``, ``target_1``, ``target_2``, ``risk_level`` and ``reason``.
    scan_name : str
        Human‑readable identifier for the scan (e.g. "sample_scan").
    """
    if df.empty:
        logger.warning("Attempted to save an empty scan result for %s – nothing persisted", scan_name)
        return

    df = df.copy()
    if "listed_on" not in df.columns or df["listed_on"].isna().any() or df["listed_on"].eq("").any():
        listing_map = get_listed_on_map(df["symbol"].dropna().astype(str).tolist())
        df["listed_on"] = df.apply(
            lambda row: row.get("listed_on")
            if pd.notnull(row.get("listed_on")) and row.get("listed_on") != ""
            else listing_map.get(str(row.get("symbol", "")).strip().upper()),
            axis=1,
        )
    init_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        now_iso = datetime.utcnow().isoformat()
        # Ensure the DataFrame has the expected columns; missing columns are filled with None
        expected_cols = [
            "symbol",
            "listed_on",
            "setup_type",
            "final_score",
            "entry",
            "stop_loss",
            "target_1",
            "target_2",
            "exit",
            "latest_close",
            "avg_volume20",
            "technical_score",
            "document_score",
            "fundamental_score",
            "swing_window",
            "risk_level",
            "reason",
        ]
        for col in expected_cols:
            if col not in df.columns:
                df[col] = None
        records = []
        for _, row in df.iterrows():
            records.append(
                (
                    scan_name,
                    now_iso,
                    row.get("symbol"),
                    row.get("listed_on"),
                    row.get("setup_type"),
                    float(row.get("final_score")) if pd.notnull(row.get("final_score")) else None,
                    float(row.get("entry")) if pd.notnull(row.get("entry")) else None,
                    float(row.get("stop_loss")) if pd.notnull(row.get("stop_loss")) else None,
                    float(row.get("target_1")) if pd.notnull(row.get("target_1")) else None,
                    float(row.get("target_2")) if pd.notnull(row.get("target_2")) else None,
                    float(row.get("exit")) if pd.notnull(row.get("exit")) else None,
                    float(row.get("latest_close")) if pd.notnull(row.get("latest_close")) else None,
                    float(row.get("avg_volume20")) if pd.notnull(row.get("avg_volume20")) else None,
                    float(row.get("technical_score")) if pd.notnull(row.get("technical_score")) else None,
                    float(row.get("document_score")) if pd.notnull(row.get("document_score")) else None,
                    float(row.get("fundamental_score")) if pd.notnull(row.get("fundamental_score")) else None,
                    row.get("swing_window"),
                    row.get("risk_level"),
                    json.dumps(row.get("reason")) if row.get("reason") is not None else None,
                )
            )
        conn.executemany(
            """
            INSERT INTO scan_results (
                scan_name, scan_time, symbol, listed_on, setup_type, final_score,
                entry, stop_loss, target_1, target_2, exit, latest_close,
                avg_volume20, technical_score, document_score, fundamental_score,
                swing_window, risk_level, reason
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            records,
        )
        conn.commit()
        logger.info("Saved %d scan rows for %s", len(records), scan_name)
    finally:
        conn.close()


def load_latest_scan() -> Optional[pd.DataFrame]:
    """Load the most recent scan (by ``scan_time``) from the SQLite DB.

    Returns
    -------
    pandas.DataFrame or None
        DataFrame with the same columns as saved in ``save_scan_results``. If the
        database is empty, ``None`` is returned.
    """
    if not os.path.exists(DB_PATH):
        logger.warning("SQLite DB not found at %s – no scans to load", DB_PATH)
        return None
    conn = sqlite3.connect(DB_PATH)
    try:
        # Find the latest scan_time stored in the table
        cur = conn.execute("SELECT MAX(scan_time) FROM scan_results")
        latest_time_row = cur.fetchone()
        if not latest_time_row or not latest_time_row[0]:
            logger.info("No scan entries found in the database")
            return None
        latest_time = latest_time_row[0]
        df = pd.read_sql_query(
            """
            SELECT
                symbol, listed_on, setup_type, final_score, technical_score, document_score,
                fundamental_score, latest_close, avg_volume20, entry, exit,
                stop_loss, target_1, target_2, swing_window, risk_level, reason
            FROM scan_results
            WHERE scan_time = ?
            """,
            conn,
            params=(latest_time,),
        )
        if "listed_on" in df.columns and (df["listed_on"].isna().any() or df["listed_on"].eq("").any()):
            listing_map = get_listed_on_map(df["symbol"].dropna().astype(str).tolist())
            df["listed_on"] = df.apply(
                lambda row: row.get("listed_on")
                if pd.notnull(row.get("listed_on")) and row.get("listed_on") != ""
                else listing_map.get(str(row.get("symbol", "")).strip().upper()),
                axis=1,
            )
        # Convert the stored reason string back to a list if possible. The ast
        # fallback keeps older local DB rows readable.
        def _parse_reason(val):
            if isinstance(val, str):
                try:
                    return json.loads(val)
                except Exception:
                    if val.startswith("["):
                        try:
                            import ast
                            return ast.literal_eval(val)
                        except Exception:
                            return [val]
            return val
        df["reason"] = df["reason"].apply(_parse_reason)
        return df
    finally:
        conn.close()
