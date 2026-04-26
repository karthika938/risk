import sys
import os
import pandas as pd
import sqlite3

# Import Project modules
from etl.pipeline import extract_data, transform_data, load_data
from analytics.risk_metrics import compute_stock_metrics, compute_forex_metrics, compute_portfolio_summary
from reports.generator import create_html_report

# Asset symbol configuration
US_STOCKS = ["AAPL", "MSFT", "TSLA", "GOOGL", "AMZN", "META", "NVDA", "JPM", "BAC", "BK"]
INDIA_STOCKS = [
    "TCS.NS", "INFY.NS", "HDFCBANK.NS", "RELIANCE.NS", "WIPRO.NS", 
    "ICICIBANK.NS", "AXISBANK.NS", "TATAMOTORS.NS", "SUNPHARMA.NS", "LT.NS"
]
FOREX_PAIRS = ["USDINR=X", "EURUSD=X", "GBPUSD=X", "USDJPY=X"]

def run_project():
    """
    Main Orchestrator following Step 1-6.
    """
    print("="*40)
    print("Financial Data Pipeline Starting (v2.0)")
    print("="*40)
    
    # Symbols to download
    symbols = US_STOCKS + INDIA_STOCKS + FOREX_PAIRS
    
    # 1. Extract
    print("\n[Step 1] Extracting data...")
    try:
        raw_df = extract_data(symbols, start_date="2019-01-01", end_date="2024-01-01")
        print(f"  ✅ US Stocks   : {len(US_STOCKS)} symbols downloaded")
        print(f"  ✅ India Stocks: {len(INDIA_STOCKS)} symbols downloaded")
        print(f"  ✅ Forex Pairs : {len(FOREX_PAIRS)} pairs downloaded")
    except Exception as e:
        print(f"  FAILED in Step 1 Extractor: {e}")
        return
    
    # 2. Transform
    print("\n[Step 2] Transforming data...")
    clean_df, cleaning_stats = transform_data(raw_df, US_STOCKS, INDIA_STOCKS, FOREX_PAIRS)
    
    # 3. Load to DB
    print("\n[Step 3] Loading to database...")
    load_summary = load_data(clean_df)
    
    # 4. Analytics
    print("\n[Step 4] Calculating risk metrics...")
    stock_metrics = compute_stock_metrics(clean_df[clean_df["Asset_Type"].str.contains("Stock")])
    forex_metrics = compute_forex_metrics(clean_df[clean_df["Asset_Type"] == "Forex"])
    ps = compute_portfolio_summary(stock_metrics, forex_metrics)
    
    print(f"  🏆 Best Sharpe : {ps['Best Stock']} ({stock_metrics.loc[stock_metrics['Symbol']==ps['Best Stock'], 'Sharpe Ratio'].values[0]:.2f})")
    worst_stock = stock_metrics.loc[stock_metrics['Symbol']==ps['Worst Stock']]
    print(f"  ⚠️  Worst VaR  : {ps['Worst Stock']} ({worst_stock['VaR 95%'].values[0]*100:.2f}%)")
    
    # Just show one forex trend as sample
    one_fx = forex_metrics.iloc[0]
    print(f"  📈 Forex trend : {one_fx['Pair']} {one_fx['Trend Direction']}")
    
    # 5. Generate Report
    print("\n[Step 5] Generating report...")
    create_html_report(ps, stock_metrics, forex_metrics, cleaning_stats, clean_df)
    
    # 6. Final Summary table in terminal
    print("\n[Step 6] Final Summary:")
    print(f"  Total Assets  : {ps['Total Assets']}")
    counts = stock_metrics["Signal"].value_counts()
    print(f"  Safe Stocks   : {counts.get('Safe', 0)}")
    print(f"  Watch Stocks  : {counts.get('Watch', 0)}")
    print(f"  Risky Stocks  : {counts.get('Risky', 0)}")
    
    print("\n" + "="*40)
    print("Project Execution Completed Successfully.")
    print("="*40)
    print("Run `streamlit run dashboard/app.py` for advanced dashboard analysis.")

if __name__ == "__main__":
    run_project()
