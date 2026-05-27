"""SwingSage Streamlit app."""

from datetime import datetime

import pandas as pd
import streamlit as st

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
        - **Refresh the Universe** tab first if the NSE or BSE counts are empty or stale.
        - Use **Scan cap** to control how deep each scan starts. Use `0` only when you want to scan every stored NSE and BSE stock.
        - Set **Candidate count** to the number of final ideas you want, such as `20`, `40`, or `100`.
        - Set **20D avg volume floor** to remove illiquid stocks from the final list.
        - Click **Scan NSE + BSE** in the Screen tab and review the ranked candidates.
        - Open **Sectors** to choose one sector and scan only stocks from that sector.

        #### Key terms
        - **Universe** is the local database of NSE and BSE listed stocks that the scanner can analyze.
        - **BSE CSV source** is optional. Leave it blank to use the default BSE source, or provide your own BSE scrip-master/bhavcopy CSV source.
        - **Live symbols** is a small comma-separated watchlist for the Live Quotes tab only, for example `RELIANCE,TCS,INFY`.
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
                <div class="terminal-title">SwingSage Terminal</div>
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
    st.markdown("### Workspace")
    st.caption("Universe, live quotes, and scan criteria")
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
    st.header("Live")
    live_symbols_input = st.text_input("Live symbols", value="RELIANCE,TCS,INFY")

nse_count = count_stocks("NSE")
bse_count = count_stocks("BSE")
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
                render_dark_table(final_df[display_cols])

                selected_symbol = st.selectbox("Inspect candidate chart", options=list(final_df["symbol"]))
                price_df = get_price_history(selected_symbol)
                if not price_df.empty:
                    st.line_chart(price_df.set_index("date")["close"], height=280)

    st.subheader("Latest Saved Candidates")
    latest_df = load_latest_scan()
    if latest_df is None or latest_df.empty:
        st.caption("No saved scan yet.")
    else:
        render_dark_table(latest_df)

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
        sector_options = sectors_df["sector"].tolist()
        selected_sector = st.pills(
            "Select sector",
            options=sector_options,
            default=sector_options[0],
            selection_mode="single",
        )
        sector_summary_cols = ["sector", "stock_count", "exchanges"]
        render_dark_table(sectors_df[sector_summary_cols])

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
                        render_dark_table(sector_final_df[display_cols])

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
    live_symbols = [item.strip().upper() for item in live_symbols_input.split(",") if item.strip()]
    if not icici_credentials_available():
        st.info(f"Set {', '.join(get_missing_icici_credentials())} to enable ICICI Breeze live quotes.")
    elif st.button("Refresh Live Quotes", use_container_width=True):
        with st.spinner("Fetching live quotes from ICICI Breeze..."):
            try:
                quotes_df = get_live_quotes(live_symbols)
                render_dark_table(quotes_df)
            except Exception as exc:
                st.error(f"Failed to fetch ICICI live quotes: {exc}")

st.caption("Research tool only. Validate data, liquidity, and risk before trading.")
