"""Exchange universe ingestion for NSE and BSE."""

from __future__ import annotations

import io
import logging
import os
from typing import Optional

import pandas as pd
import requests

from src.data.database import upsert_stocks

logger = logging.getLogger(__name__)

NSE_EQUITY_URL = os.getenv(
    "NSE_EQUITY_URL",
    "https://archives.nseindia.com/content/equities/EQUITY_L.csv",
)
BSE_EQUITY_URL = os.getenv("BSE_EQUITY_URL", "")
BSE_SECURITIES_API = "https://api.bseindia.com/BseIndiaAPI/api/ListofScripData/w"
BSE_GROUPS = (
    "A",
    "B",
    "E",
    "F",
    "FC",
    "GC",
    "I",
    "IF",
    "IP",
    "M",
    "MS",
    "MT",
    "P",
    "R",
    "T",
    "TS",
    "W",
    "X",
    "XD",
    "XT",
    "Y",
    "Z",
    "ZP",
    "ZY",
)


def _read_csv_url(url: str) -> pd.DataFrame:
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/csv,application/csv,text/plain,*/*",
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return pd.read_csv(io.StringIO(response.text))


def _read_bse_active_equities() -> pd.DataFrame:
    rows = []
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.bseindia.com",
        "Referer": "https://www.bseindia.com/",
    }
    for group in BSE_GROUPS:
        response = requests.get(
            BSE_SECURITIES_API,
            params={
                "scripcode": "",
                "Group": group,
                "industry": "",
                "segment": "Equity",
                "status": "Active",
            },
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, list):
            rows.extend(payload)
    return pd.DataFrame(rows)


def _normalise_nse(raw: pd.DataFrame) -> pd.DataFrame:
    required = {"SYMBOL", "NAME OF COMPANY"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"NSE file missing required columns: {sorted(missing)}")

    series = raw[" SERIES"] if " SERIES" in raw.columns else raw.get("SERIES")
    columns = {col.strip().lower().replace(" ", "_"): col for col in raw.columns}

    def pick(*names: str):
        for name in names:
            if name in columns:
                return raw[columns[name]]
        return None

    sector = pick("sector", "macro", "basic_industry")
    industry = pick("industry", "industry_name", "basic_industry")
    df = pd.DataFrame(
        {
            "symbol": raw["SYMBOL"].astype(str).str.strip().str.upper(),
            "company_name": raw["NAME OF COMPANY"].astype(str).str.strip(),
            "isin": raw[" ISIN NUMBER"].astype(str).str.strip() if " ISIN NUMBER" in raw.columns else None,
            "sector": sector.astype(str).str.strip() if sector is not None else None,
            "industry": industry.astype(str).str.strip() if industry is not None else None,
            "series": series.astype(str).str.strip() if series is not None else None,
            "scrip_code": None,
        }
    )
    if "series" in df.columns:
        df = df[df["series"].fillna("EQ").eq("EQ")]
    return df.drop_duplicates(subset="symbol")


def _normalise_bse(raw: pd.DataFrame) -> pd.DataFrame:
    columns = {col.strip().lower().replace(" ", "_"): col for col in raw.columns}

    def pick(*names: str):
        for name in names:
            if name in columns:
                return raw[columns[name]]
        return None

    symbol = pick("symbol", "scrip_id", "instrument_code", "security_id")
    company = pick("security_name", "scrip_name", "scrip_name", "sc_name", "name", "company_name", "issuer_name")
    scrip_code = pick("scrip_code", "scrip_cd", "sc_code", "security_code")
    isin = pick("isin", "isin_code", "isin_number")
    series = pick("security_type_flag", "sc_type", "group_name", "group")
    sector = pick("sector", "sector_name", "industry", "industry_name")
    industry = pick("industry", "industry_name", "igroup_name", "i_group_name")

    if symbol is None and scrip_code is None:
        raise ValueError("BSE file must include a symbol/security id or scrip code column")

    if symbol is None:
        symbol = scrip_code
    if company is None:
        company = symbol

    df = pd.DataFrame(
        {
            "symbol": symbol.astype(str).str.strip().str.upper(),
            "company_name": company.astype(str).str.strip(),
            "isin": isin.astype(str).str.strip() if isin is not None else None,
            "sector": sector.astype(str).str.strip() if sector is not None else None,
            "industry": industry.astype(str).str.strip() if industry is not None else None,
            "series": series.astype(str).str.strip() if series is not None else None,
            "scrip_code": scrip_code.astype(str).str.strip() if scrip_code is not None else None,
        }
    )
    if "series" in df.columns:
        df = df[~df["series"].fillna("").str.upper().isin(["MF", "DB", "GS"])]
    return df.drop_duplicates(subset="symbol")


def refresh_nse_universe(url: str = NSE_EQUITY_URL) -> int:
    """Download NSE listed equities and store them locally."""
    df = _normalise_nse(_read_csv_url(url))
    return upsert_stocks(df, exchange="NSE", source=url)


def refresh_bse_universe(url: Optional[str] = None) -> int:
    """Download BSE listed equities and store them locally.

    Uses BSE's public active-equity JSON endpoint by default. A CSV URL can be
    supplied for scrip-master/bhavcopy override imports.
    """
    source = url or BSE_EQUITY_URL
    if source:
        df = _normalise_bse(_read_csv_url(source))
        return upsert_stocks(df, exchange="BSE", source=source)

    df = _normalise_bse(_read_bse_active_equities())
    return upsert_stocks(df, exchange="BSE", source=BSE_SECURITIES_API)
