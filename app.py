"""SwingSage Streamlit app."""

from datetime import datetime
from html import escape

import pandas as pd
import streamlit as st
import yfinance as yf

from src.data.database import (
    backfill_stock_sectors,
    count_stocks,
    load_latest_scan,
    load_sectors,
    load_stocks,
    load_stocks_by_sector,
    save_scan_batch,
    save_scan_results,
)
from src.data.nse_universe import load_nse_universe
from src.scanner import scan_symbols
from src.services.icici_market import (
    get_live_quotes,
    get_missing_icici_credentials,
    icici_credentials_available,
)
from src.services.price_data import get_price_history
from src.services.universe_ingestion import refresh_bse_universe, refresh_nse_universe

INDIA_INDEX_TICKERS = {
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "Bank Nifty": "^NSEBANK",
    "Nifty IT": "^CNXIT",
}

INDIA_SECTOR_INDEX_TICKERS = {
    "Auto": "^CNXAUTO",
    "Financial Services": "NIFTY_FIN_SERVICE.NS",
    "FMCG": "^CNXFMCG",
    "IT": "^CNXIT",
    "Metal": "^CNXMETAL",
    "Pharma": "^CNXPHARMA",
    "Realty": "^CNXREALTY",
}

st.set_page_config(page_title="SwingSage Scanner", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --bg: #070b12;
        --panel: #0d1420;
        --panel-2: #111a29;
        --line: #243247;
        --muted: #8390a3;
        --text: #e8edf5;
        --green: #37c979;
        --red: #ff5f66;
        --amber: #f4bd4f;
        --blue: #55a7ff;
    }
    .stApp {
        background:
            linear-gradient(180deg, rgba(17, 26, 41, 0.92), rgba(7, 11, 18, 1) 320px),
            var(--bg);
        color: var(--text);
    }
    section[data-testid="stSidebar"] {
        background: #060a10;
        border-right: 1px solid var(--line);
    }
    section[data-testid="stSidebar"] * {
        color: var(--text);
    }
    div[data-testid="stSidebarHeader"] {
        padding-top: 1rem;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1480px;
    }
    h1, h2, h3 {
        letter-spacing: 0;
    }
    h1 {
        font-size: 1.6rem;
        margin-bottom: 0.15rem;
    }
    h2 {
        font-size: 1.02rem;
        margin-top: 1.1rem;
        padding-top: 0.3rem;
        border-top: 1px solid var(--line);
    }
    h3 {
        font-size: 0.9rem;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, rgba(17, 26, 41, 0.96), rgba(13, 20, 32, 0.96));
        border: 1px solid var(--line);
        border-radius: 6px;
        padding: 0.65rem 0.75rem;
        min-height: 84px;
    }
    div[data-testid="stMetricLabel"] {
        color: var(--muted);
        font-size: 0.72rem;
        text-transform: uppercase;
    }
    div[data-testid="stMetricValue"] {
        color: var(--text);
        font-size: 1.45rem;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 6px;
        overflow: hidden;
    }
    .stButton > button {
        border-radius: 5px;
        border: 1px solid #2f4059;
        background: #142033;
        color: var(--text);
        min-height: 2.35rem;
        font-weight: 600;
    }
    .stButton > button:hover {
        border-color: var(--blue);
        color: #ffffff;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(180deg, #23835b, #166142);
        border-color: #2aa36f;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.25rem;
        border-bottom: 1px solid var(--line);
    }
    .stTabs [data-baseweb="tab"] {
        height: 2.45rem;
        border-radius: 5px 5px 0 0;
        color: var(--muted);
        padding: 0 0.9rem;
    }
    .stTabs [aria-selected="true"] {
        background: var(--panel-2);
        color: var(--text);
    }
    input, textarea, [data-baseweb="input"] {
        background: #080d15 !important;
        border-color: var(--line) !important;
        color: var(--text) !important;
    }
    div[data-testid="stSegmentedControl"] button,
    button[data-testid="stBaseButton-segmented_control"],
    button[data-testid="stBaseButton-pills"],
    div[data-testid="stNumberInput"] button,
    button[data-testid^="stNumberInput"],
    div[data-testid="stSelectbox"] div[data-baseweb="select"] {
        background: #0b121d !important;
        color: var(--text) !important;
        border-color: #334761 !important;
    }
    div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
    div[data-testid="stSegmentedControl"] button[aria-checked="true"],
    button[data-testid="stBaseButton-segmented_control"]:focus,
    button[data-testid="stBaseButton-segmented_control"]:active,
    button[data-testid="stBaseButton-pills"]:focus,
    button[data-testid="stBaseButton-pills"]:active {
        background: #16304b !important;
        color: #ffffff !important;
        border-color: var(--blue) !important;
    }
    button[data-testid="stBaseButton-pills"]:hover {
        background: #111c2d !important;
        color: #ffffff !important;
        border-color: var(--blue) !important;
    }
    div[data-testid="stRadio"] label,
    div[data-testid="stRadio"] label * {
        color: var(--text) !important;
    }
    div[data-testid="stRadio"] div[role="radiogroup"] {
        gap: 1rem;
    }
    div[data-baseweb="popover"],
    div[data-baseweb="menu"] {
        background: #0b121d !important;
        color: var(--text) !important;
    }
    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        padding: 0.2rem 0 0.35rem;
    }
    .sidebar-logo {
        display: inline-flex;
        width: 2.35rem;
        height: 2.35rem;
        align-items: center;
        justify-content: center;
        border-radius: 6px;
        background: linear-gradient(135deg, #1e7f5d, #245d94);
        border: 1px solid #3b6c8e;
        color: #ffffff;
        font-weight: 900;
        letter-spacing: 0;
    }
    .sidebar-brand-title {
        color: var(--text);
        font-size: 1.1rem;
        font-weight: 800;
        line-height: 1.1;
    }
    .sidebar-brand-subtitle {
        color: var(--muted);
        font-size: 0.74rem;
        margin-top: 0.1rem;
    }
    .live-trade-card {
        border: 1px solid var(--line);
        border-radius: 6px;
        background: linear-gradient(180deg, rgba(17, 26, 41, 0.96), rgba(10, 16, 26, 0.96));
        padding: 0.8rem;
        margin-top: 1rem;
    }
    .reason-card {
        border: 1px solid var(--line);
        border-left: 3px solid var(--amber);
        border-radius: 6px;
        background: rgba(13, 20, 32, 0.92);
        padding: 0.75rem 0.85rem;
        margin: 0.75rem 0 1rem;
    }
    .reason-title {
        color: var(--text);
        font-size: 0.92rem;
        font-weight: 800;
        margin-bottom: 0.25rem;
    }
    .reason-subtitle {
        color: var(--muted);
        font-size: 0.76rem;
        margin-bottom: 0.45rem;
    }
    .terminal-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding: 0.85rem 1rem;
        border: 1px solid var(--line);
        border-radius: 6px;
        background: linear-gradient(90deg, rgba(13, 20, 32, 0.98), rgba(17, 26, 41, 0.96));
        margin-bottom: 0.85rem;
    }
    .terminal-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: var(--text);
    }
    .terminal-subtitle {
        color: var(--muted);
        font-size: 0.82rem;
        margin-top: 0.15rem;
    }
    .status-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        justify-content: flex-end;
    }
    .status-pill {
        border: 1px solid var(--line);
        background: #08101b;
        border-radius: 999px;
        padding: 0.3rem 0.6rem;
        color: var(--muted);
        font-size: 0.76rem;
        white-space: nowrap;
    }
    .status-pill strong {
        color: var(--text);
        font-weight: 600;
    }
    .st-key-help_button {
        position: fixed;
        top: 4.65rem;
        right: 1rem;
        z-index: 1000;
        width: 7rem;
    }
    .st-key-help_button button {
        border-radius: 5px;
        border: 1px solid #3a4d68;
        background: #142033;
        color: var(--text);
        min-height: 2.35rem;
        font-weight: 700;
    }
    .st-key-help_button button:hover {
        border-color: var(--blue);
        color: #ffffff;
    }
    .section-note {
        border: 1px solid var(--line);
        border-left: 3px solid var(--blue);
        border-radius: 5px;
        background: rgba(13, 20, 32, 0.76);
        color: var(--muted);
        padding: 0.65rem 0.75rem;
        font-size: 0.82rem;
    }
    .market-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.65rem;
        margin: 0.85rem 0 1rem;
    }
    .market-tile {
        background: linear-gradient(180deg, rgba(17, 26, 41, 0.96), rgba(13, 20, 32, 0.96));
        border: 1px solid var(--line);
        border-radius: 6px;
        padding: 0.7rem 0.8rem;
        min-width: 0;
    }
    .market-label {
        color: var(--muted);
        font-size: 0.7rem;
        text-transform: uppercase;
        margin-bottom: 0.28rem;
    }
    .market-value {
        color: var(--text);
        font-size: 1.32rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .market-workbench {
        display: grid;
        grid-template-columns: minmax(260px, 1fr) minmax(360px, 1.55fr) minmax(260px, 1fr);
        gap: 0.75rem;
        align-items: start;
    }
    .market-panel {
        border: 1px solid var(--line);
        border-radius: 6px;
        background: #0a101a;
        overflow: hidden;
        margin-bottom: 0.75rem;
    }
    .market-panel-title {
        display: flex;
        justify-content: space-between;
        gap: 0.5rem;
        padding: 0.58rem 0.7rem;
        border-bottom: 1px solid var(--line);
        background: #101927;
        color: var(--text);
        font-size: 0.9rem;
        font-weight: 700;
    }
    .market-panel-body {
        padding: 0.35rem 0.45rem 0.5rem;
    }
    .mini-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.76rem;
        color: var(--text);
    }
    .mini-table th {
        color: #b9c4d6;
        background: #151f2d;
        font-weight: 700;
        text-align: right;
        padding: 0.42rem 0.45rem;
    }
    .mini-table th:first-child,
    .mini-table td:first-child {
        text-align: left;
    }
    .mini-table td {
        border-bottom: 1px solid rgba(36, 50, 71, 0.72);
        padding: 0.42rem 0.45rem;
        text-align: right;
    }
    .positive {
        color: var(--green);
        font-weight: 700;
    }
    .negative {
        color: var(--red);
        font-weight: 700;
    }
    .neutral {
        color: var(--muted);
        font-weight: 700;
    }
    .market-search input {
        min-height: 2.45rem;
    }
    .table-wrap {
        border: 1px solid var(--line);
        border-radius: 6px;
        overflow: auto;
        max-height: 520px;
        margin-top: 0.65rem;
        background: #080d15;
    }
    table.dark-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.78rem;
        color: var(--text);
        min-width: 920px;
    }
    table.dark-table thead th {
        position: sticky;
        top: 0;
        background: #121d2d;
        color: #b9c4d6;
        text-transform: uppercase;
        font-size: 0.68rem;
        font-weight: 700;
        border-bottom: 1px solid var(--line);
        padding: 0.55rem 0.65rem;
        text-align: left;
        z-index: 2;
    }
    table.dark-table tbody td {
        border-bottom: 1px solid rgba(36, 50, 71, 0.72);
        padding: 0.5rem 0.65rem;
        vertical-align: top;
        background: #080d15;
    }
    table.dark-table tbody tr:nth-child(even) td {
        background: #0b121d;
    }
    table.dark-table tbody tr:hover td {
        background: #132033;
    }
    @media (max-width: 760px) {
        .terminal-header {
            align-items: flex-start;
            flex-direction: column;
        }
        .status-strip {
            justify-content: flex-start;
        }
        .market-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .market-workbench {
            grid-template-columns: 1fr;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.dialog("SwingSage Help", width="large")
def show_help_dialog() -> None:
    st.markdown(
        """
        #### What this app does
        SwingSage keeps a local NSE/BSE stock universe, scans that universe for 5-10 trading day swing candidates, ranks them, and shows suggested entry, exit, and stop-loss levels.

        #### How to use it
        - Start on **India Market** for a Koyfin-style overview of Indian indices, sectors, local universe coverage, and latest saved swing candidates.
        - Switch to **Scanner Workspace** for the tools built so far: all-market scan, sector scan, universe refresh, and ICICI live quotes.
        - **Refresh the Universe** tab first if the NSE or BSE counts are empty or stale.
        - Use **Scan cap** to control how deep each scan starts. Use `0` only when you want to scan every stored NSE and BSE stock.
        - Set **Candidate count** to the number of final ideas you want, such as `20`, `40`, or `100`.
        - Set **20D avg volume floor** to remove illiquid stocks from the final list.
        - Click **Scan NSE + BSE** in the Screen tab and review the ranked candidates.
        - Open **Sectors** to choose one sector and scan only stocks from that sector.

        #### Key terms
        - **Universe** is the local database of NSE and BSE listed stocks that the scanner can analyze.
        - **BSE CSV source** is optional. Leave it blank to use the default BSE source, or provide your own BSE scrip-master/bhavcopy CSV source.
        - **Live Trade Launcher** uses an exchange combo box plus stock selector to fetch a live ICICI quote for one symbol.
        - **Listed on** shows whether a stock came from NSE, BSE, or both.
        - **Sector** comes from the exchange universe data when available. Stocks without sector metadata appear as `Unclassified`.

        #### Reading the result table
        - **Final score** combines technical, document, and fundamental scores.
        - **Entry** is the suggested trigger area for the trade idea.
        - **Exit** and **target_2** are profit-taking levels.
        - **Stop loss** is the invalidation level for risk control.
        - **Reason** explains why the scanner liked or filtered the setup.
        """
    )


header = st.container()
with header:
    st.markdown('<div class="terminal-header">', unsafe_allow_html=True)
    title_col, help_col = st.columns([5, 1.15], vertical_alignment="center")
    with title_col:
        st.markdown(
            """
            <div>
                <div class="terminal-title">SwingSage Scanner</div>
                <div class="terminal-subtitle">NSE/BSE universe storage, document-aware fundamentals, and 5-10 day swing candidates</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with help_col:
        if st.button("Help", key="help_button", use_container_width=True):
            show_help_dialog()
    st.markdown(
        f"""
        <div class="status-strip">
            <div class="status-pill">Mode <strong>Research</strong></div>
            <div class="status-pill">Window <strong>5-10D</strong></div>
            <div class="status-pill">Updated <strong>{datetime.now().strftime("%d %b %Y %H:%M")}</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_dark_table(df: pd.DataFrame) -> None:
    """Render a compact dark table that matches the terminal UI."""
    display_df = df.copy()
    for col in display_df.columns:
        display_df[col] = display_df[col].apply(
            lambda value: "; ".join(map(str, value)) if isinstance(value, list) else value
        )
    st.markdown(
        f'<div class="table-wrap">{display_df.to_html(index=False, escape=True, classes="dark-table")}</div>',
        unsafe_allow_html=True,
    )


def format_reason(value: object) -> str:
    """Format stored scanner reasons for display."""
    if isinstance(value, list):
        return "\n".join(f"- {item}" for item in value)
    if pd.isna(value):
        return "No reason stored for this candidate."
    text = str(value).strip()
    return text or "No reason stored for this candidate."


def format_reason_html(value: object) -> str:
    """Format stored scanner reasons as safe HTML."""
    if isinstance(value, list):
        items = [str(item) for item in value if str(item).strip()]
    elif pd.isna(value):
        items = []
    else:
        text = str(value).strip()
        items = [text] if text else []
    if not items:
        return "<p>No reason stored for this candidate.</p>"
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def render_selectable_candidate_table(df: pd.DataFrame, key: str, caption: str) -> str:
    """Render candidates as clickable rows and show selected reason."""
    display_df = df.copy().reset_index(drop=True)
    if "reason" not in display_df.columns:
        display_df["reason"] = ""

    table_df = display_df.drop(columns=["reason"], errors="ignore")
    for col in table_df.columns:
        table_df[col] = table_df[col].apply(
            lambda value: "; ".join(map(str, value)) if isinstance(value, list) else value
        )
    st.caption(caption)
    selection = st.dataframe(
        table_df,
        key=key,
        hide_index=True,
        use_container_width=True,
        on_select="rerun",
        selection_mode="single-row",
    )
    selected_rows = selection.selection.rows if selection and selection.selection else []
    selected_index = selected_rows[0] if selected_rows else 0

    selected_row = display_df.loc[selected_index]
    selected_symbol = str(selected_row.get("symbol", "Selected stock"))
    st.markdown(
        f"""
        <div class="reason-card">
            <div class="reason-title">Reason</div>
            <div class="reason-subtitle">{escape(selected_symbol)}</div>
            {format_reason_html(selected_row.get("reason"))}
        </div>
        """,
        unsafe_allow_html=True,
    )
    return selected_symbol


def render_top_swing_candidates(df: pd.DataFrame) -> str:
    """Render latest candidates as clickable rows and show selected reason."""
    return render_selectable_candidate_table(
        df,
        key="top_swing_candidate_table",
        caption="Click a row to view the reason below.",
    )


def _format_number(value: object) -> str:
    if pd.isna(value):
        return "-"
    return f"{float(value):,.2f}"


def _format_pct(value: object) -> str:
    if pd.isna(value):
        return "-"
    return f"{float(value):+.2f}%"


def render_mini_table(df: pd.DataFrame, columns: list[str]) -> None:
    """Render a compact dashboard table."""
    if df.empty:
        st.caption("No data available.")
        return

    display_df = df[columns].copy()
    html_rows = []
    for _, row in display_df.iterrows():
        cells = []
        for col in columns:
            value = row[col]
            css_class = ""
            if col in {"Chg", "%"} and pd.notna(value):
                css_class = "positive" if float(value) > 0 else "negative" if float(value) < 0 else "neutral"
            if col == "Price":
                text = _format_number(value)
            elif col == "%":
                text = _format_pct(value)
            elif col == "Chg" and pd.notna(value):
                text = f"{float(value):+.2f}"
            else:
                text = str(value) if pd.notna(value) else "-"
            cells.append(f'<td class="{css_class}">{text}</td>')
        html_rows.append(f"<tr>{''.join(cells)}</tr>")

    headers = "".join(f"<th>{col}</th>" for col in columns)
    st.markdown(
        f'<table class="mini-table"><thead><tr>{headers}</tr></thead><tbody>{"".join(html_rows)}</tbody></table>',
        unsafe_allow_html=True,
    )


def render_market_panel(title: str, body_fn, action: str = "↗") -> None:
    st.markdown(
        f"""
        <div class="market-panel">
            <div class="market-panel-title"><span>{title}</span><span>{action}</span></div>
            <div class="market-panel-body">
        """,
        unsafe_allow_html=True,
    )
    body_fn()
    st.markdown("</div></div>", unsafe_allow_html=True)


@st.cache_data(ttl=300)
def fetch_market_snapshot(tickers: dict[str, str]) -> pd.DataFrame:
    """Fetch India market snapshots from Yahoo Finance when available."""
    rows = []
    for label, ticker in tickers.items():
        try:
            hist = yf.Ticker(ticker).history(period="7d", interval="1d")
            if hist.empty or "Close" not in hist.columns:
                rows.append({"Name": label, "Price": None, "Chg": None, "%": None})
                continue
            closes = hist["Close"].dropna()
            latest = float(closes.iloc[-1])
            previous = float(closes.iloc[-2]) if len(closes) > 1 else latest
            change = latest - previous
            pct_change = (change / previous * 100) if previous else 0
            rows.append({"Name": label, "Price": latest, "Chg": change, "%": pct_change})
        except Exception:
            rows.append({"Name": label, "Price": None, "Chg": None, "%": None})
    return pd.DataFrame(rows)


@st.cache_data(ttl=300)
def fetch_normalized_performance(tickers: dict[str, str], period: str = "1mo") -> pd.DataFrame:
    """Return normalized index performance, base 0%, for the chart."""
    series = []
    for label, ticker in tickers.items():
        try:
            hist = yf.Ticker(ticker).history(period=period, interval="1d")
            if hist.empty or "Close" not in hist.columns:
                continue
            closes = hist["Close"].dropna()
            if closes.empty:
                continue
            normalized = (closes / closes.iloc[0] - 1) * 100
            frame = normalized.reset_index()
            frame.columns = ["date", "return_pct"]
            frame["index"] = label
            series.append(frame)
        except Exception:
            continue
    if not series:
        return pd.DataFrame(columns=["date", "index", "return_pct"])
    return pd.concat(series, ignore_index=True)


def render_india_market_dashboard(nse_count: int, bse_count: int) -> None:
    index_df = fetch_market_snapshot(INDIA_INDEX_TICKERS)
    sector_index_df = fetch_market_snapshot(INDIA_SECTOR_INDEX_TICKERS)
    sectors_df = load_sectors()
    latest_df = load_latest_scan()
    chart_df = fetch_normalized_performance(INDIA_INDEX_TICKERS)

    st.markdown('<div class="market-search">', unsafe_allow_html=True)
    search_term = st.text_input(
        "Search",
        value="",
        placeholder="Search Indian stock, sector, or scanner function",
        label_visibility="collapsed",
    )
    st.markdown("</div>", unsafe_allow_html=True)
    if search_term:
        all_stocks = pd.concat([load_stocks("NSE"), load_stocks("BSE")], ignore_index=True)
        matches = all_stocks[
            all_stocks["symbol"].str.contains(search_term, case=False, na=False)
            | all_stocks["company_name"].str.contains(search_term, case=False, na=False)
        ].head(20)
        render_dark_table(matches[["exchange", "symbol", "company_name", "sector", "industry"]])

    left_col, center_col, right_col = st.columns([1.05, 1.65, 1.05], gap="small")
    with left_col:
        render_market_panel(
            "India Equity Markets",
            lambda: render_mini_table(index_df, ["Name", "Price", "Chg", "%"]),
        )
        render_market_panel(
            "India Equity Sectors",
            lambda: render_mini_table(sector_index_df, ["Name", "Price", "Chg", "%"]),
        )
        render_market_panel(
            "Local Universe",
            lambda: render_mini_table(
                pd.DataFrame(
                    [
                        {"Name": "NSE stocks", "Price": nse_count, "Chg": None, "%": None},
                        {"Name": "BSE stocks", "Price": bse_count, "Chg": None, "%": None},
                        {"Name": "Sectors tracked", "Price": len(sectors_df), "Chg": None, "%": None},
                    ]
                ),
                ["Name", "Price", "Chg", "%"],
            ),
        )

    with center_col:
        render_market_panel(
            "India Market Pulse",
            lambda: render_dark_table(
                pd.DataFrame(
                    [
                        {
                            "Signal": "Coverage",
                            "Detail": f"{nse_count + bse_count:,} stored NSE/BSE listings available for scanning.",
                        },
                        {
                            "Signal": "Sector map",
                            "Detail": f"{len(sectors_df)} India sectors are available for sector-first scanning.",
                        },
                        {
                            "Signal": "Swing workflow",
                            "Detail": "Open Scanner Workspace to run all-market or sector-specific eligibility scans.",
                        },
                    ]
                )
            ),
            action="",
        )
        st.markdown(
            '<div class="market-panel"><div class="market-panel-title"><span>Normalized Performance</span><span>1M</span></div><div class="market-panel-body">',
            unsafe_allow_html=True,
        )
        if chart_df.empty:
            st.caption("Live index history is unavailable right now.")
        else:
            st.line_chart(chart_df, x="date", y="return_pct", color="index", height=360)
        st.markdown("</div></div>", unsafe_allow_html=True)

    with right_col:
        top_sector_df = (
            sectors_df.sort_values("stock_count", ascending=False)
            .rename(columns={"sector": "Name", "stock_count": "Price"})
            .head(10)
        )
        top_sector_df["Chg"] = None
        top_sector_df["%"] = None
        render_market_panel(
            "Largest Stored Sectors",
            lambda: render_mini_table(top_sector_df, ["Name", "Price", "Chg", "%"]),
        )
        if latest_df is None or latest_df.empty:
            signal_df = pd.DataFrame(
                [{"Name": "No saved scan", "Price": None, "Chg": None, "%": None}]
            )
        else:
            signal_df = latest_df[["symbol", "final_score", "latest_close"]].head(8).rename(
                columns={"symbol": "Name", "final_score": "Price", "latest_close": "Chg"}
            )
            signal_df["%"] = None
        render_market_panel(
            "Latest Swing Candidates",
            lambda: render_mini_table(signal_df, ["Name", "Price", "Chg", "%"]),
        )


@st.cache_data(ttl=300)
def load_symbol_options(exchange: str) -> list[str]:
    stocks_df = load_stocks(exchange)
    if stocks_df.empty:
        return []
    return stocks_df["symbol"].dropna().astype(str).sort_values().unique().tolist()


def render_live_trade_launcher(key_prefix: str, default_symbol: str = "RELIANCE") -> None:
    """Render exchange + stock controls for quote/trade initiation."""
    st.markdown('<div class="live-trade-card">', unsafe_allow_html=True)
    st.markdown("#### Live Trade Launcher")
    exchange_col, symbol_col, action_col = st.columns([0.8, 1.7, 1], vertical_alignment="bottom")
    with exchange_col:
        exchange = st.selectbox("Exchange", options=["NSE", "BSE"], key=f"{key_prefix}_exchange")
    symbol_options = load_symbol_options(exchange)
    if default_symbol not in symbol_options and symbol_options:
        default_symbol = symbol_options[0]
    with symbol_col:
        selected_symbol = st.selectbox(
            "Stock name",
            options=symbol_options or [default_symbol],
            index=(symbol_options.index(default_symbol) if default_symbol in symbol_options else 0),
            key=f"{key_prefix}_symbol",
        )
    with action_col:
        fetch_quote = st.button("Fetch Live Quote", key=f"{key_prefix}_quote", use_container_width=True)

    if fetch_quote:
        if not icici_credentials_available():
            st.info(f"Set {', '.join(get_missing_icici_credentials())} to enable ICICI Breeze live quotes.")
        else:
            with st.spinner(f"Fetching {exchange} live quote for {selected_symbol}..."):
                try:
                    quote_df = get_live_quotes([selected_symbol], exchange_code=exchange)
                    if not quote_df.empty:
                        quote_df.insert(0, "exchange", exchange)
                    render_dark_table(quote_df)
                except Exception as exc:
                    st.error(f"Failed to fetch live quote: {exc}")
    st.markdown("</div>", unsafe_allow_html=True)


def run_swing_scan(
    universe_df: pd.DataFrame,
    result_count: int,
    scan_limit: int,
    min_avg_volume: int,
) -> tuple[pd.DataFrame, int]:
    """Run the shared NSE/BSE swing scan workflow for any stock subset."""
    if universe_df.empty:
        return pd.DataFrame(), 0

    max_symbols = None if scan_limit == 0 else int(scan_limit)
    scan_depth = None if max_symbols is None else max(max_symbols * 8, int(result_count) * 4)
    scan_df = universe_df.head(scan_depth).copy() if scan_depth else universe_df.copy()
    if "exchange" in scan_df.columns:
        scan_df["_scan_order"] = scan_df.groupby("exchange").cumcount()
        scan_df = scan_df.sort_values(["_scan_order", "exchange"]).drop(columns=["_scan_order"])

    scan_input_df = scan_df[["symbol", "exchange"]].rename(columns={"exchange": "listed_on"})
    candidate_pool_size = max(100, int(result_count) * 4)
    scanner_batch_size = None if max_symbols is None else max_symbols * max(1, scan_df["exchange"].nunique())
    results_df = scan_symbols(
        scan_input_df,
        limit=candidate_pool_size,
        max_symbols=scanner_batch_size,
        tradable_only=True,
        min_results=candidate_pool_size,
    )

    if "avg_volume20" in results_df.columns:
        results_df = results_df[results_df["avg_volume20"].fillna(0) >= min_avg_volume]
    return results_df.head(int(result_count)).copy(), len(scan_df)


with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-logo">SS</div>
            <div>
                <div class="sidebar-brand-title">SwingSage Scanner</div>
                <div class="sidebar-brand-subtitle">India swing research</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.header("Universe")
    bse_source = st.text_input(
        "BSE CSV source",
        value="",
    )
    st.header("Screen")
    scan_limit = st.number_input(
        "Scan cap",
        min_value=0,
        value=25,
        step=25,
    )
    result_count = st.number_input(
        "Candidate count",
        min_value=5,
        max_value=100,
        value=20,
        step=5,
    )
    min_avg_volume = st.number_input("20D avg volume floor", min_value=0, value=100_000, step=10_000)

nse_count = count_stocks("NSE")
bse_count = count_stocks("BSE")
active_page = st.segmented_control(
    "Workspace page",
    options=["India Market", "Scanner Workspace"],
    default="India Market",
    label_visibility="collapsed",
)
if active_page == "India Market":
    render_india_market_dashboard(nse_count, bse_count)
    st.caption("Research tool only. Validate data, liquidity, and risk before trading.")
    st.stop()

scan_target = "All NSE+BSE" if scan_limit == 0 else f"{scan_limit} each"
st.markdown(
    f"""
    <div class="market-grid">
        <div class="market-tile">
            <div class="market-label">NSE stocks in DB</div>
            <div class="market-value">{nse_count:,}</div>
        </div>
        <div class="market-tile">
            <div class="market-label">BSE stocks in DB</div>
            <div class="market-value">{bse_count:,}</div>
        </div>
        <div class="market-tile">
            <div class="market-label">Scan target</div>
            <div class="market-value">{scan_target} / exch</div>
        </div>
        <div class="market-tile">
            <div class="market-label">Output</div>
            <div class="market-value">Top {int(result_count)}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_screen, tab_sectors, tab_universe, tab_live = st.tabs(["Screen", "Sectors", "Universe", "Live Quotes"])

with tab_screen:
    st.subheader("Swing Screener")
    st.markdown(
        """
        <div class="section-note">
        Ranks NSE and BSE stocks for a 5-10 trading day swing window using technical trend,
        recent corporate announcements, and available fundamental metrics.
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button(f"Scan NSE + BSE and Finalise Top {int(result_count)}", type="primary", use_container_width=True):
        nse_universe_df = load_stocks("NSE")
        bse_universe_df = load_stocks("BSE")
        if nse_universe_df.empty and bse_universe_df.empty:
            st.error("NSE and BSE universes are empty. Refresh the exchange universes first.")
        else:
            universe_df = pd.concat([nse_universe_df, bse_universe_df], ignore_index=True)
            total_available = len(nse_universe_df) + len(bse_universe_df)
            with st.spinner("Scanning NSE and BSE universe. Full-market scans can take a while..."):
                final_df, processed_symbols = run_swing_scan(
                    universe_df,
                    result_count=int(result_count),
                    scan_limit=int(scan_limit),
                    min_avg_volume=int(min_avg_volume),
                )

            save_scan_batch(
                f"nse_bse_swing_top{int(result_count)}",
                "NSE+BSE",
                requested_symbols=total_available,
                processed_symbols=processed_symbols,
                notes="5-10 day swing scan",
            )
            if not final_df.empty:
                save_scan_results(final_df, f"nse_bse_swing_top{int(result_count)}")

            if final_df.empty:
                st.warning("No tradable candidates passed the setup, risk, and liquidity filters.")
            else:
                display_cols = [
                    "rank",
                    "symbol",
                    "listed_on",
                    "setup_type",
                    "final_score",
                    "fundamental_score",
                    "technical_score",
                    "document_score",
                    "latest_close",
                    "entry",
                    "exit",
                    "stop_loss",
                    "target_2",
                    "risk_level",
                    "swing_window",
                    "reason",
                ]
                if len(final_df) < int(result_count):
                    st.warning(
                        f"Found {len(final_df)} candidates after scanning {processed_symbols} stocks. "
                        "Increase Scan cap or lower filters to search deeper."
                    )
                else:
                    st.success(f"Top {int(result_count)} swing candidates finalised.")
                render_selectable_candidate_table(
                    final_df[display_cols],
                    key="fresh_scan_candidate_table",
                    caption="Click a candidate row to view why it was selected.",
                )

                selected_symbol = st.selectbox("Inspect candidate chart", options=list(final_df["symbol"]))
                price_df = get_price_history(selected_symbol)
                if not price_df.empty:
                    st.line_chart(price_df.set_index("date")["close"], height=280)

    st.subheader("Top Swing candidates")
    latest_df = load_latest_scan()
    if latest_df is None or latest_df.empty:
        st.caption("No saved scan yet.")
        default_live_symbol = "RELIANCE"
    else:
        default_live_symbol = render_top_swing_candidates(latest_df)

    render_live_trade_launcher("screen_live_trade", default_live_symbol)

with tab_sectors:
    st.subheader("Sector Screener")
    st.markdown(
        """
        <div class="section-note">
        Select a sector from the stored NSE/BSE universe, then run the same swing-trade eligibility scan used on the main Screen tab.
        </div>
        """,
        unsafe_allow_html=True,
    )
    sector_exchange = st.radio("Sector universe", options=["All", "NSE", "BSE"], horizontal=True)
    sector_exchange_filter = None if sector_exchange == "All" else sector_exchange
    inferred_count = backfill_stock_sectors()
    if inferred_count:
        st.caption(f"Inferred sectors for {inferred_count:,} existing stocks from company names.")
    sectors_df = load_sectors(sector_exchange_filter)
    if sectors_df.empty:
        st.warning("No sectors found yet. Refresh the NSE and BSE universes first.")
    else:
        sector_summary_cols = ["sector", "stock_count", "exchanges"]
        sector_table_df = sectors_df[sector_summary_cols].copy().reset_index(drop=True)
        st.caption("Click a sector row to view stocks and scan that sector.")
        sector_selection = st.dataframe(
            sector_table_df,
            key="sector_screener_table",
            hide_index=True,
            use_container_width=True,
            on_select="rerun",
            selection_mode="single-row",
        )
        selected_sector_rows = (
            sector_selection.selection.rows
            if sector_selection and sector_selection.selection
            else []
        )
        selected_sector_index = selected_sector_rows[0] if selected_sector_rows else 0
        selected_sector = str(sector_table_df.loc[selected_sector_index, "sector"])

        if selected_sector:
            sector_stocks_df = load_stocks_by_sector(selected_sector, sector_exchange_filter)
            st.markdown(f"#### {selected_sector} Stocks")
            if sector_stocks_df.empty:
                st.caption("No stocks stored for this sector.")
            else:
                render_dark_table(
                    sector_stocks_df[
                        ["exchange", "symbol", "company_name", "sector", "industry", "series", "scrip_code"]
                    ].head(80)
                )
                if st.button(
                    f"Scan {selected_sector} for Top {int(result_count)}",
                    type="primary",
                    use_container_width=True,
                ):
                    with st.spinner(f"Scanning {selected_sector} stocks for swing-trade setups..."):
                        sector_final_df, processed_symbols = run_swing_scan(
                            sector_stocks_df,
                            result_count=int(result_count),
                            scan_limit=int(scan_limit),
                            min_avg_volume=int(min_avg_volume),
                        )
                    scan_name = f"sector_{selected_sector.lower().replace(' ', '_')}_top{int(result_count)}"
                    save_scan_batch(
                        scan_name,
                        sector_exchange if sector_exchange != "All" else "NSE+BSE",
                        requested_symbols=len(sector_stocks_df),
                        processed_symbols=processed_symbols,
                        notes=f"Sector swing scan: {selected_sector}",
                    )
                    if not sector_final_df.empty:
                        save_scan_results(sector_final_df, scan_name)

                    if sector_final_df.empty:
                        st.warning("No stocks in this sector passed the setup, risk, and liquidity filters.")
                    else:
                        display_cols = [
                            "rank",
                            "symbol",
                            "listed_on",
                            "setup_type",
                            "final_score",
                            "fundamental_score",
                            "technical_score",
                            "document_score",
                            "latest_close",
                            "entry",
                            "exit",
                            "stop_loss",
                            "target_2",
                            "risk_level",
                            "swing_window",
                            "reason",
                        ]
                        st.success(f"Found {len(sector_final_df)} swing candidates in {selected_sector}.")
                        render_selectable_candidate_table(
                            sector_final_df[display_cols],
                            key=f"sector_scan_candidate_table_{selected_sector}",
                            caption="Click a candidate row to view why it was selected.",
                        )

with tab_universe:
    st.subheader("Exchange Universe")
    action_cols = st.columns([1, 1, 2])
    with action_cols[0]:
        if st.button("Refresh NSE Universe", use_container_width=True):
            with st.spinner("Downloading NSE listed equities and storing them locally..."):
                try:
                    inserted = refresh_nse_universe()
                    st.success(f"Stored {inserted} NSE equities.")
                except Exception as exc:
                    st.error(f"NSE universe refresh failed: {exc}")
    with action_cols[1]:
        if st.button("Refresh BSE Universe", use_container_width=True):
            with st.spinner("Downloading BSE equities and storing them locally..."):
                try:
                    inserted = refresh_bse_universe(bse_source or None)
                    st.success(f"Stored {inserted} BSE equities.")
                except Exception as exc:
                    st.error(f"BSE universe refresh failed: {exc}")
    with action_cols[2]:
        st.markdown(
            """
            <div class="section-note">
            Refresh NSE/BSE once to build the local SQLite universe. Leave the BSE source blank for the public active-equity endpoint.
            </div>
            """,
            unsafe_allow_html=True,
        )

    universe_view = st.radio("Preview exchange", options=["NSE", "BSE"], horizontal=True)
    preview_df = load_stocks(universe_view, limit=40)
    if preview_df.empty and universe_view == "NSE":
        try:
            preview_df = load_nse_universe("data/sample_nse_equity.csv")
            st.warning("No NSE universe found in DB yet. Showing bundled sample only until you refresh NSE.")
        except Exception:
            preview_df = pd.DataFrame()
    if not preview_df.empty:
        render_dark_table(preview_df)

with tab_live:
    st.subheader("ICICI Live Market Updates")
    render_live_trade_launcher("live_tab_trade", "RELIANCE")

st.caption("Research tool only. Validate data, liquidity, and risk before trading.")
