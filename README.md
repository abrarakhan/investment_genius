# SwingSage NSE Stock Scanner

Streamlit app and scoring pipeline for storing NSE/BSE listed universes locally and ranking combined NSE+BSE stocks for 5-10 day swing-trade candidates.

## Setup

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

## Run The App

```bash
./.venv/bin/streamlit run app.py
```

The app stores exchange universes and scan output in `data/scanner.db`.

Workflow:

1. Refresh NSE Universe to download and store listed NSE equities.
2. Refresh BSE Universe to download active BSE equities from BSE's public securities endpoint, or optionally provide a BSE scrip-master/bhavcopy CSV source.
3. Run the swing scan to finalise the top 20 candidates across NSE and BSE.

The ranking combines technical trend, recent corporate announcements, and available fundamental metrics from yfinance. Listed exchange, entry, exit, target, stop loss, and 5-10 day window are shown in the output table.

## ICICI Breeze Live Quotes

Set these environment variables before starting Streamlit:

```bash
export ICICI_BREEZE_API_KEY="..."
export ICICI_BREEZE_API_SECRET="..."
export ICICI_BREEZE_SESSION_TOKEN="..."
./.venv/bin/streamlit run app.py
```

The live quotes panel uses ICICI Breeze `get_quotes` for NSE cash-equity symbols.

## Run Tests

```bash
./.venv/bin/python -m pytest -q
```

## Current Notes

- NSE corporate announcements can be rate-limited by NSE's public website; failures are logged and treated as no recent documents.
- Fundamental metrics use yfinance company data where available.
- Price history depends on yfinance network availability.
- Live quotes depend on valid ICICI Breeze credentials and symbol-code compatibility.
- Full NSE scans can take a long time. Use the development scan cap for quick test batches, or set it to `0` for all stored NSE symbols.
