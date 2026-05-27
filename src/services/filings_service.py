import logging
from typing import List, Dict
from datetime import datetime, timedelta

import requests

logger = logging.getLogger(__name__)

NSE_HOME = "https://www.nseindia.com"
NSE_ANNOUNCEMENTS_URL = f"{NSE_HOME}/api/corporate-announcements"


def _nse_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json,text/plain,*/*",
            "Referer": f"{NSE_HOME}/companies-listing/corporate-filings-announcements",
        }
    )
    try:
        session.get(NSE_HOME, timeout=10)
    except Exception:
        logger.debug("NSE cookie warm-up failed", exc_info=True)
    return session


def _normalise_announcement(row: Dict) -> Dict:
    title = (
        row.get("desc")
        or row.get("attchmntText")
        or row.get("sm_name")
        or row.get("subject")
        or ""
    )
    text = " ".join(
        str(value)
        for value in [
            row.get("desc"),
            row.get("attchmntText"),
            row.get("sm_name"),
            row.get("details"),
        ]
        if value
    )
    return {
        "title": title,
        "date": row.get("an_dt") or row.get("date") or row.get("sort_date"),
        "category": row.get("smIndustry") or row.get("category") or row.get("announcementType"),
        "link": row.get("attchmntFile") or row.get("file_url"),
        "text": text,
    }


def get_recent_filings(symbol: str, lookback_days: int = 30) -> List[Dict]:
    """Fetch recent NSE corporate announcements for a symbol.

    NSE's public website may throttle or reject automated requests; failures are
    logged and treated as no documents rather than breaking the scan.
    """
    to_date = datetime.now()
    from_date = to_date - timedelta(days=lookback_days)
    params = {
        "index": "equities",
        "symbol": symbol.upper(),
        "from_date": from_date.strftime("%d-%m-%Y"),
        "to_date": to_date.strftime("%d-%m-%Y"),
    }
    try:
        response = _nse_session().get(NSE_ANNOUNCEMENTS_URL, params=params, timeout=15)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        logger.warning("Could not fetch NSE filings for %s: %s", symbol, exc)
        return []

    if isinstance(payload, dict):
        rows = payload.get("data") or payload.get("rows") or []
    elif isinstance(payload, list):
        rows = payload
    else:
        rows = []

    return [_normalise_announcement(row) for row in rows if isinstance(row, dict)]
