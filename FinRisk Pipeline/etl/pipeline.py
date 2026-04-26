import yfinance as yf
import pandas as pd
import sqlite3
import os
import json

def extract_data(symbols, start_date="2019-01-01", end_date="2024-01-01"):
    """
    Extracts historical data for symbols from yfinance.
    Saves raw files to data/raw/
    """
    os.makedirs("data/raw", exist_ok=True)
    all_data = []
    
    print(f"[Step 1] Extracting data from {start_date} to {end_date}...")
    
    for symbol in symbols:
        try:
            print(f"  Downloading {symbol}...")
            df = yf.download(symbol, start=start_date, end=end_date)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df.reset_index(inplace=True)
            df["Symbol"] = symbol
            
            # Save raw data for individual symbol
            df.to_csv(f"data/raw/{symbol.replace('=X', '_FX')}_raw.csv", index=False)
            all_data.append(df)
        except Exception as e:
            print(f"  FAILED to download {symbol}: {e}")
            
    if not all_data:
        raise ValueError("No data extracted.")
        
    full_df = pd.concat(all_data, ignore_index=True)
    print(f"  📦 Total rows extracted: {len(full_df)}")
    return full_df

def transform_data(df, us_stocks, india_stocks, forex_pairs):
    """
    Standardize dates, filter bad quality data, compute features and returns.
    Implements Scalable Processing by logging steps.
    """
    initial_rows = len(df)
    
    # 1. Standardize date format
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime('%Y-%m-%d')
    
    # 2. Asset Type Tagging
    df["Asset_Type"] = "Unknown"
    df.loc[df["Symbol"].isin(us_stocks), "Asset_Type"] = "US_Stock"
    df.loc[df["Symbol"].isin(india_stocks), "Asset_Type"] = "India_Stock"
    df.loc[df["Symbol"].isin(forex_pairs), "Asset_Type"] = "Forex"
    
    # 3. Handle Nulls (Only critical columns)
    df.dropna(subset=["Close", "Symbol"], inplace=True)
    nulls_count = initial_rows - len(df)
    
    # 4. Filter Volume (Only for stocks, forex doesn't have volume often)
    bad_volume = 0
    stocks_mask = df["Asset_Type"].str.contains("Stock")
    # Replace Volume nulls for stocks with 0, then filter
    df.loc[stocks_mask, "Volume"] = df.loc[stocks_mask, "Volume"].fillna(0)
    bad_volume_df = df[stocks_mask & (df["Volume"] <= 0)]
    bad_volume = len(bad_volume_df)
    df = df[~(stocks_mask & (df["Volume"] <= 0))]
    
    # 5. Daily Returns
    df = df.sort_values(by=["Symbol", "Date"])
    df["Daily_Return"] = df.groupby("Symbol")["Close"].pct_change()
    df.dropna(subset=["Daily_Return"], inplace=True)
    
    # 6. Market Cap Category based on average volume
    avg_vol = df.groupby("Symbol")["Volume"].transform('mean')
    # Large Cap if avg volume > median, else Mid Cap
    median_vol = avg_vol[stocks_mask].median()
    df["Market_Cap_Category"] = "N/A"
    df.loc[stocks_mask & (avg_vol > median_vol), "Market_Cap_Category"] = "Large_Cap"
    df.loc[stocks_mask & (avg_vol <= median_vol), "Market_Cap_Category"] = "Mid_Cap"

    final_rows = len(df)
    print(f"[Step 2] Transformation complete.")
    print(f"  🧹 Nulls removed       : {nulls_count}")
    print(f"  🧹 Bad volume removed  : {bad_volume}")
    print(f"  ✅ Clean rows remaining: {final_rows}")
    
    cleaning_stats = {
        "initial": initial_rows,
        "nulls": nulls_count,
        "bad_volume": bad_volume,
        "final": final_rows
    }
    
    return df, cleaning_stats

def load_data(df, db_path="database/market.db"):
    """
    Saves cleaned data to CSV and loads into SQLite database.
    Separates assets into 3 tables: us_stocks, india_stocks, forex_pairs.
    """
    os.makedirs("data/cleaned", exist_ok=True)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Save full cleaned dataset
    df.to_csv("data/cleaned/market_data_cleaned.csv", index=False)
    
    conn = sqlite3.connect(db_path)
    
    # Split by Asset Type
    us_data = df[df["Asset_Type"] == "US_Stock"]
    india_data = df[df["Asset_Type"] == "India_Stock"]
    forex_data = df[df["Asset_Type"] == "Forex"]
    
    # Chunked loading to DB
    us_data.to_sql("us_stocks", conn, if_exists="replace", index=False, chunksize=5000)
    india_data.to_sql("india_stocks", conn, if_exists="replace", index=False, chunksize=5000)
    forex_data.to_sql("forex_pairs", conn, if_exists="replace", index=False, chunksize=5000)
    
    conn.close()
    
    print(f"[Step 3] Data loaded into {db_path}.")
    print(f"  ✅ us_stocks    : {len(us_data)} rows")
    print(f"  ✅ india_stocks : {len(india_data)} rows")
    print(f"  ✅ forex_pairs  : {len(forex_data)} rows")
    
    load_summary = {
        "us": len(us_data),
        "india": len(india_data),
        "forex": len(forex_data)
    }
    return load_summary

# Future Scalability Comments:
# For Big Data scaling:
# 1. Apache Spark: Replace pandas with PySpark (pyspark.sql) for distributed transformations.
# 2. Database: Migrate SQLite to PostgreSQL or TimeScaleDB for multi-user transactional access.
# 3. Real-time: Integration with Kafka/Confluent for streaming market data using 'yfinance-streaming'.
