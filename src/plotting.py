import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from src.data_loader import fetch_price_history


def price_history_figure(ticker: str, buy_date, buy_price=None):
    """Interactive Plotly line chart for a single stock since buy date."""
    hist = fetch_price_history(ticker, buy_date)

    if hist.empty:
        fig = go.Figure()
        fig.add_annotation(text=f"No price data for {ticker}", showarrow=False)
        return fig

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hist.index,
        y=hist["Close"],
        mode="lines",
        name=ticker,
        line=dict(width=2),
        hovertemplate="%{x|%b %d, %Y}<br>$%{y:,.2f}<extra></extra>",
    ))

    if buy_price is not None:
        fig.add_hline(
            y=buy_price,
            line_dash="dash",
            line_color="gray",
            annotation_text=f"Buy ${buy_price:,.2f}",
        )

    fig.update_layout(
        title=f"{ticker} – Price Since Purchase",
        xaxis_title="Date",
        yaxis_title="Price ($)",
        template="plotly_white",
        hovermode="x unified",
        height=420,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig


def portfolio_allocation_chart(table: pd.DataFrame):
    """Pie chart showing current-value allocation across tickers."""
    fig = px.pie(
        table,
        values="current_value",
        names="ticker",
        title="Portfolio Allocation (by Current Value)",
        hole=0.4,
        template="plotly_white",
    )
    fig.update_traces(textinfo="label+percent", hovertemplate="%{label}: $%{value:,.2f}<extra></extra>")
    fig.update_layout(height=400, margin=dict(l=20, r=20, t=50, b=20))
    return fig


def profit_bar_chart(table: pd.DataFrame):
    """Horizontal bar chart of profit/loss per stock."""
    df = table.sort_values("profit", ascending=True).copy()
    colors = ["#ef4444" if v < 0 else "#22c55e" for v in df["profit"]]

    fig = go.Figure(go.Bar(
        x=df["profit"],
        y=df["ticker"],
        orientation="h",
        marker_color=colors,
        hovertemplate="%{y}: $%{x:,.2f}<extra></extra>",
    ))
    fig.update_layout(
        title="Profit / Loss by Stock",
        xaxis_title="Profit ($)",
        yaxis_title="",
        template="plotly_white",
        height=max(250, len(df) * 50),
        margin=dict(l=60, r=20, t=50, b=40),
    )
    return fig
