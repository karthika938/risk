import streamlit as st
import pandas as pd
import sqlite3
import os
import sys

# Project imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from analytics.risk_metrics import compute_stock_metrics, compute_forex_metrics, compute_portfolio_summary

st.set_page_config(page_title="Financial Data Pipeline Dashboard", layout="wide")

def load_data(db_path="database/market.db"):
    if not os.path.exists(db_path):
        st.error("Market database not found. Please run main.py first.")
        return None, None
    conn = sqlite3.connect(db_path)
    stocks_df = pd.read_sql("SELECT * FROM market_data", conn) # Wait, I saved by type or as full?
    # Actually, pipeline.py saves full cleaned data to data/cleaned/market_data_cleaned.csv
    # And loads 3 separate tables to market.db
    # Let me load from CSV for easiest full view, or join tables.
    # Actually, I'll load from CSV as it contains all metadata.
    conn.close()
    return pd.read_csv("data/cleaned/market_data_cleaned.csv")

st.title("Financial Risk Analytics Dashboard")
st.markdown("### Advanced Monitoring & Portfolio Quantitative Analysis")

df = None
if os.path.exists("data/cleaned/market_data_cleaned.csv"):
    df = pd.read_csv("data/cleaned/market_data_cleaned.csv")
    df["Date"] = pd.to_datetime(df["Date"])
else:
    st.info("Run `python main.py` to populate data.")

if df is not None:
    # --- Sidebar Filters ---
    st.sidebar.header("Filter Analytics")
    
    # Date Range
    min_date = df["Date"].min()
    max_date = df["Date"].max()
    date_range = st.sidebar.date_input("Select Date Range", value=(min_date, max_date))
    
    # Asset Type
    asset_types = df["Asset_Type"].unique()
    selected_asset = st.sidebar.multiselect("Select Asset Type", asset_types, default=list(asset_types))
    
    # Signal filter (Only for stocks)
    stock_metrics = compute_stock_metrics(df[df["Asset_Type"].str.contains("Stock")])
    forex_metrics = compute_forex_metrics(df[df["Asset_Type"] == "Forex"])
    
    signals = ["All", "Safe", "Watch", "Risky"]
    selected_signal = st.sidebar.selectbox("Signal Selection", signals)
    
    # Filtering Logic
    filtered_df = df[df["Asset_Type"].isin(selected_asset)]
    mask = (filtered_df["Date"] >= pd.Timestamp(date_range[0])) & (filtered_df["Date"] <= pd.Timestamp(date_range[1]))
    filtered_df = filtered_df[mask]
    
    filtered_stock_metrics = stock_metrics.copy()
    if selected_signal != "All":
        filtered_stock_metrics = filtered_stock_metrics[filtered_stock_metrics["Signal"] == selected_signal]
    
    # Summary Metrics Row
    ps = compute_portfolio_summary(stock_metrics, forex_metrics)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Assets Tracked", ps["Total Assets"])
    col2.metric("Portfolio Sharpe", f"{ps['Avg Sharpe Ratio']:.2f}")
    col3.metric("Portfolio VaR", f"{ps['Portfolio VaR']*100:.2f}%")
    col4.metric("Market Status", "Stable" if ps['Avg Sharpe Ratio'] > 1 else "Volatile")

    # --- Risk Table ---
    st.markdown("---")
    st.subheader("Asset Risk Table")
    # Formatting for display
    display_stocks = filtered_stock_metrics.copy()
    display_stocks["Daily Return"] = (display_stocks["Daily Return"] * 100).map("{:,.3f}%".format)
    display_stocks["Sharpe Ratio"] = display_stocks["Sharpe Ratio"].map("{:,.2f}".format)
    display_stocks["VaR 95%"] = (display_stocks["VaR 95%"] * 100).map("{:,.2f}%".format)
    display_stocks["Volatility"] = (display_stocks["Volatility"] * 100).map("{:,.2f}%".format)
    display_stocks["Max Drawdown"] = (display_stocks["Max Drawdown"] * 100).map("{:,.2f}%".format)
    st.table(display_stocks.head(15))

    # --- Charts ---
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Sharpe Ratio Comparison")
        st.bar_chart(filtered_stock_metrics.set_index("Symbol")["Sharpe Ratio"])
    with c2:
        st.subheader("VaR 95% Comparison (%)")
        st.bar_chart(filtered_stock_metrics.set_index("Symbol")["VaR 95%"] * 100)
    
    # Multi-Stock trend comparison
    st.markdown("---")
    st.subheader("Asset Performance Comparison")
    all_symbols = filtered_df["Symbol"].unique()
    selected_symbols = st.multiselect("Select Assets to Compare Price Trend", all_symbols, default=list(all_symbols[:3]))
    
    if selected_symbols:
        # Normalized Price Comparison
        trend_data = filtered_df[filtered_df["Symbol"].isin(selected_symbols)].pivot(index="Date", columns="Symbol", values="Close")
        trend_data_norm = (trend_data / trend_data.iloc[0]) * 100
        st.line_chart(trend_data_norm)
    
    # Forex Trends
    st.markdown("---")
    st.subheader("Forex Trend Indicators")
    st.table(forex_metrics)
    
    # Data Quality Info
    st.sidebar.markdown("---")
    st.sidebar.info("Data Pipeline Version: v2.0-Scalable")
    st.sidebar.markdown("**Scalability Guide**:")
    st.sidebar.text("- Use PySpark for 1B+ rows.")
    st.sidebar.text("- Migrate to Postgres for concurrency.")
    st.sidebar.text("- Add Kafka for low-latency.")
