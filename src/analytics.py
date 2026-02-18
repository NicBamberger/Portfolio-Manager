import pandas as pd
import math
import streamlit as st
from src.data_loader import stock_price


def load_data2(positions: str):
    """
    Read a positions CSV and return a DataFrame with profit analytics.

    The CSV must have columns: ticker, datetime, quantity.
    Handles missing/invalid data gracefully with per-row error messages.
    """
    try:
        df = pd.read_csv(positions)
    except Exception:
        st.error("Could not read the CSV file.")
        return pd.DataFrame()

    # Normalise column names (strip whitespace, lowercase)
    df.columns = [c.strip().lower() for c in df.columns]

    # Accept common alternative column names
    rename_map = {}
    for col in df.columns:
        if "tick" in col:
            rename_map[col] = "ticker"
        elif "date" in col:
            rename_map[col] = "datetime"
        elif "qty" in col or "quant" in col:
            rename_map[col] = "quantity"
    df.rename(columns=rename_map, inplace=True)

    required = {"ticker", "datetime", "quantity"}
    if not required.issubset(df.columns):
        missing = required - set(df.columns)
        st.error(f"CSV is missing required columns: {missing}")
        return pd.DataFrame()

    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")

    results = []
    errors = []

    for idx, r in df.iterrows():
        ticker = str(r["ticker"]).strip().upper()
        bdate = r["datetime"]
        q = r.get("quantity")

        # Validate row
        if not ticker or ticker == "NAN":
            continue
        if pd.isna(bdate):
            errors.append(f"Row {idx + 1}: invalid date for {ticker}")
            continue
        if q is None or (isinstance(q, float) and math.isnan(q)) or q <= 0:
            errors.append(f"Row {idx + 1}: invalid quantity for {ticker}")
            continue

        qty = int(q)

        try:
            current_val, buy_val = stock_price(ticker, bdate, qty)
        except ValueError as e:
            errors.append(f"Row {idx + 1} ({ticker}): {e}")
            continue
        except Exception as e:
            errors.append(f"Row {idx + 1} ({ticker}): unexpected error – {e}")
            continue

        profit = current_val - buy_val
        pct = (profit / buy_val) * 100 if buy_val != 0 else 0.0
        cost_per = round(buy_val / qty, 2) if qty > 0 else 0.0
        current_per = round(current_val / qty, 2) if qty > 0 else 0.0

        results.append({
            "ticker": ticker,
            "datetime": bdate,
            "quantity": qty,
            "cost_per_share": cost_per,
            "current_per_share": current_per,
            "cost": round(buy_val, 2),
            "current_value": round(current_val, 2),
            "profit": round(profit, 2),
            "return_pct": round(pct, 2),
        })

    # Show per-row warnings (not fatal)
    for err in errors:
        st.warning(err)

    if not results:
        return pd.DataFrame()

    return pd.DataFrame(results)
