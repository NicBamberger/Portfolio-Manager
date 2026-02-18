import streamlit as st
import pandas as pd
import tempfile
from datetime import date, timedelta
from src.analytics import load_data2 as load_data_table
from src.plotting import price_history_figure, portfolio_allocation_chart, profit_bar_chart

# ── Page config ──
st.set_page_config(page_title="Portfolio Manager", page_icon="📈", layout="wide")

# ── Popular tickers for suggestions ──
POPULAR_TICKERS = [
    "AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
    "BRK.B", "JPM", "V", "JNJ", "WMT", "UNH", "MA", "PG", "HD",
    "XOM", "DIS", "KO", "PEP", "CSCO", "NFLX", "ADBE", "CRM",
    "AMD", "INTC", "QCOM", "PYPL", "BA", "NKE", "MCD", "SBUX",
    "T", "VZ", "PFE", "MRK", "ABT", "TMO", "COST", "LLY",
    "AVGO", "TXN", "ORCL", "IBM", "GE", "CAT", "MMM", "GS",
    "AMGN", "GILD", "MDLZ", "ISRG", "NOW", "BKNG", "UBER",
    "SQ", "SNAP", "SPOT", "SHOP", "PLTR", "RIVN", "LCID", "SOFI",
]

# ── Login ──
def login():
    st.title("🔐 Login")
    pwd = st.text_input("Password", type="password")
    if st.button("Login"):
        if pwd == st.secrets["PASSWORD"]:
            st.session_state["logged_in"] = True
            st.rerun()
        else:
            st.error("Wrong password")

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    login()
    st.stop()

# ── Header ──
st.title("📈 Portfolio Manager")

# ── Input section ──
use_editor = st.toggle("Create positions manually instead of uploading a CSV", value=True)

if "table" not in st.session_state:
    st.session_state.table = None
if "positions" not in st.session_state:
    st.session_state.positions = []

table = None

if use_editor:
    st.subheader("Add Positions")
    st.caption("Search for a ticker, pick the date you bought, and enter how many shares you own.")

    # ── Add-position form ──
    with st.form("add_position", clear_on_submit=True):
        col_t, col_d, col_q = st.columns([2, 2, 1])

        with col_t:
            ticker_input = st.selectbox(
                "Ticker symbol",
                options=POPULAR_TICKERS,
                index=None,
                placeholder="Search or pick a ticker…",
                help="Choose from popular US stocks. You can also type to search.",
            )

        with col_d:
            buy_date = st.date_input(
                "Buy date",
                value=date.today() - timedelta(days=365),
                min_value=date(2000, 1, 1),
                max_value=date.today(),
                help="The date you purchased the shares.",
            )

        with col_q:
            shares = st.number_input(
                "Number of shares",
                min_value=1,
                value=1,
                step=1,
                help="How many shares you bought.",
            )

        submitted = st.form_submit_button("➕ Add Position", use_container_width=True)

        if submitted:
            if ticker_input:
                st.session_state.positions.append({
                    "ticker": ticker_input,
                    "datetime": buy_date.strftime("%Y-%m-%d"),
                    "quantity": int(shares),
                })
            else:
                st.warning("Please select a ticker.")

    # ── Show current positions & allow removal ──
    if st.session_state.positions:
        st.markdown("**Your positions:**")
        pos_df = pd.DataFrame(st.session_state.positions)
        st.dataframe(
            pos_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "ticker": st.column_config.TextColumn("Ticker"),
                "datetime": st.column_config.TextColumn("Buy Date"),
                "quantity": st.column_config.NumberColumn("Shares", format="%d"),
            },
        )

        col_upd, col_clr = st.columns(2)
        with col_upd:
            update_clicked = st.button("🔄 Update Portfolio", type="primary", use_container_width=True)
        with col_clr:
            if st.button("🗑️ Clear All", use_container_width=True):
                st.session_state.positions = []
                st.session_state.table = None
                st.rerun()

        if update_clicked:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="w") as tmp:
                pos_df.to_csv(tmp, index=False)
                positions_path = tmp.name

            with st.spinner("Fetching stock data…"):
                result = load_data_table(positions_path)
            if result is not None and not result.empty:
                st.session_state.table = result
                st.rerun()
            else:
                st.error("Could not load any positions. Check your inputs above.")
                st.stop()
    else:
        st.info("Add at least one position above, then click **Update Portfolio**.")

    table = st.session_state.table

else:
    uploaded = st.file_uploader("Upload CSV file", type=["csv"], key="csv_upload")
    if uploaded is None:
        st.info("Upload a CSV with columns: **ticker**, **datetime** (YYYY-MM-DD), **quantity**.")
        st.stop()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(uploaded.getvalue())
        positions_path = tmp.name

    with st.spinner("Fetching stock data…"):
        table = load_data_table(positions_path)
    if table is not None and not table.empty:
        st.session_state.table = table
    else:
        st.error("Could not load positions from that CSV. Check the file format.")
        st.stop()

# ── Guard: nothing loaded yet ──
if table is None or table.empty:
    st.stop()

# ═══════════════════════════════════════════════════
#  DASHBOARD
# ═══════════════════════════════════════════════════

st.divider()

# ── KPI metrics row ──
total_cost = table["cost"].sum()
total_value = table["current_value"].sum()
total_profit = table["profit"].sum()
total_return = (total_profit / total_cost * 100) if total_cost else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Invested", f"${total_cost:,.2f}")
k2.metric("Current Value", f"${total_value:,.2f}")
k3.metric("Total Profit", f"${total_profit:,.2f}",
          delta=f"{total_return:+.2f}%")
k4.metric("Positions", f"{len(table)}")

st.divider()

# ── Holdings table ──
st.subheader("📋 Holdings")
display_cols = ["ticker", "quantity", "cost_per_share", "current_per_share",
                "cost", "current_value", "profit", "return_pct"]
display_df = table[[c for c in display_cols if c in table.columns]].copy()

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "ticker": st.column_config.TextColumn("Ticker"),
        "quantity": st.column_config.NumberColumn("Shares", format="%d"),
        "cost_per_share": st.column_config.NumberColumn("Buy Price", format="$%.2f"),
        "current_per_share": st.column_config.NumberColumn("Current Price", format="$%.2f"),
        "cost": st.column_config.NumberColumn("Total Cost", format="$%.2f"),
        "current_value": st.column_config.NumberColumn("Market Value", format="$%.2f"),
        "profit": st.column_config.NumberColumn("Profit / Loss", format="$%.2f"),
        "return_pct": st.column_config.NumberColumn("Return", format="%.2f%%"),
    },
)

st.divider()

# ── Charts row: allocation + profit bar ──
st.subheader("📊 Analytics")
col_left, col_right = st.columns(2)

with col_left:
    st.plotly_chart(portfolio_allocation_chart(table), use_container_width=True)

with col_right:
    st.plotly_chart(profit_bar_chart(table), use_container_width=True)

st.divider()

# ── Per-stock price history ──
st.subheader("📉 Price History")
ticker = st.selectbox("Select stock", sorted(table["ticker"].unique()))

row = table[table["ticker"] == ticker].iloc[0]
buy_date = row["datetime"]
buy_price = row.get("cost_per_share")

fig = price_history_figure(ticker, buy_date, buy_price=buy_price)
st.plotly_chart(fig, use_container_width=True)

