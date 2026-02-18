import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import streamlit as st


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_history(ticker: str, start: str) -> pd.DataFrame:
    """Cached wrapper around yfinance to avoid redundant API calls."""
    stock = yf.Ticker(ticker)
    hist = stock.history(start=start, interval="1d")
    if hist.empty:
        return pd.DataFrame()
    hist.index = hist.index.tz_localize(None)
    return hist


def stock_price(ticker: str, bdate, quant: int):
    """
    Return (current_value, buy_value) for *quant* shares of *ticker*
    bought on *bdate*.

    Handles weekends/holidays by picking the nearest trading day
    on or after the buy date.
    """
    if isinstance(bdate, str):
        bdate = pd.Timestamp(bdate)
    if hasattr(bdate, "to_pydatetime"):
        bdate = bdate.to_pydatetime()
    if hasattr(bdate, "tzinfo") and bdate.tzinfo is not None:
        bdate = bdate.replace(tzinfo=None)

    # Pull history starting a few days before buy-date to handle edge cases
    start_str = (bdate - timedelta(days=5)).strftime("%Y-%m-%d")
    hist = _fetch_history(ticker, start_str)

    if hist.empty:
        raise ValueError(
            f"No data found for ticker \'{ticker}\'. "
            "Check the symbol is valid on Yahoo Finance."
        )

    # --- buy price: first available close on or after bdate ---
    mask = hist.index >= pd.Timestamp(bdate)
    after = hist.loc[mask]
    if after.empty:
        raise ValueError(
            f"No trading data for \'{ticker}\' on or after {bdate:%Y-%m-%d}. "
            "The buy date may be in the future or the stock may be delisted."
        )
    bprice = float(after["Close"].iloc[0])

    # --- current price: most recent close in history ---
    cprice = float(hist["Close"].iloc[-1])

    return cprice * quant, bprice * quant


@st.cache_data(ttl=300, show_spinner=False)
def fetch_price_history(ticker: str, start_date) -> pd.DataFrame:
    """Return daily close prices from start_date to today (cached)."""
    if isinstance(start_date, str):
        start_date = pd.Timestamp(start_date)
    start_str = start_date.strftime("%Y-%m-%d")
    hist = _fetch_history(ticker, start_str)
    if hist.empty:
        return pd.DataFrame()
    return hist[["Close"]].copy()
