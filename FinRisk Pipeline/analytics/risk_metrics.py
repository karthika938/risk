import numpy as np
import pandas as pd
from scipy.stats import norm

def calculate_sharpe_ratio(returns, risk_free_rate=0.05):
    """
    Annualized Sharpe ratio.
    daily_rf = (1 + risk_free_rate) ** (1/252) - 1
    """
    daily_rf = (1 + risk_free_rate) ** (1/252) - 1
    excess_returns = returns - daily_rf
    # sqrt(252) for annualization
    sharpe = np.sqrt(252) * (excess_returns.mean() / returns.std())
    return sharpe

def calculate_var(returns, confidence=0.95):
    """
    Parametric Value at Risk (VaR).
    z_score at 95% = 1.644...
    """
    mu = returns.mean()
    sigma = returns.std()
    z_score = norm.ppf(1 - confidence)
    var = (mu + z_score * sigma)
    return var

def calculate_max_drawdown(prices):
    """
    Computes Max Drawdown.
    """
    roll_max = prices.cummax()
    drawdown = prices / roll_max - 1.0
    max_drawdown = drawdown.min()
    return max_drawdown

def compute_stock_metrics(df):
    """
    Computes Sharpe, VaR, Volatility, and MDD for each stock.
    Categorizes with a Signal: Safe, Watch, or Risky.
    """
    tickers = df["Symbol"].unique()
    metrics_list = []
    
    for ticker in tickers:
        ticker_df = df[df["Symbol"] == ticker].copy()
        returns = ticker_df["Daily_Return"]
        prices = ticker_df["Close"]
        
        sharpe = calculate_sharpe_ratio(returns)
        var_95 = calculate_var(returns)
        vol = returns.std() * np.sqrt(252)
        mdd = calculate_max_drawdown(prices)
        avg_ret = returns.mean()
        
        # Signal Categorization
        if (sharpe > 1.0) and (var_95 > -0.03):
            signal = "Safe"
        elif (0.5 <= sharpe <= 1.0) or (-0.05 <= var_95 <= -0.03):
            signal = "Watch"
        else:
            signal = "Risky"
            
        metrics_list.append({
            "Symbol": ticker,
            "Asset_Type": ticker_df["Asset_Type"].iloc[0],
            "Avg Close": prices.mean(),
            "Daily Return": avg_ret,
            "Sharpe Ratio": sharpe,
            "VaR 95%": var_95,
            "Volatility": vol,
            "Max Drawdown": mdd,
            "Signal": signal
        })
        
    return pd.DataFrame(metrics_list)

def compute_forex_metrics(df):
    """
    Forex analysis: Volatility and 200-day trend direction.
    """
    pairs = df["Symbol"].unique()
    metrics_list = []
    
    for pair in pairs:
        pair_df = df[df["Symbol"] == pair].copy()
        pair_df = pair_df.sort_values("Date")
        returns = pair_df["Daily_Return"]
        vol = returns.std() * np.sqrt(252)
        
        # 200-day MA Trend
        ma_200 = pair_df["Close"].rolling(window=200).mean().iloc[-1]
        last_price = pair_df["Close"].iloc[-1]
        
        if pd.isna(ma_200):
            trend = "Neutral"
        elif last_price > ma_200 * 1.02:
            trend = "Bullish"
        elif last_price < ma_200 * 0.98:
            trend = "Bearish"
        else:
            trend = "Neutral"
            
        metrics_list.append({
            "Pair": pair,
            "Avg Rate": pair_df["Close"].mean(),
            "Volatility": vol,
            "200-Day MA": ma_200,
            "Trend Direction": trend
        })
        
    return pd.DataFrame(metrics_list)

def compute_portfolio_summary(stock_metrics, forex_metrics):
    """
    Computes overall portfolio level summary metrics.
    """
    all_sharpes = stock_metrics["Sharpe Ratio"]
    best_sharpe_row = stock_metrics.loc[all_sharpes.idxmax()]
    worst_sharpe_row = stock_metrics.loc[all_sharpes.idxmin()]
    
    portfolio_var = stock_metrics["VaR 95%"].mean()
    avg_sharpe = stock_metrics["Sharpe Ratio"].mean()
    
    most_vol_fx = forex_metrics.loc[forex_metrics["Volatility"].idxmax()]
    
    summary = {
        "Total Assets": len(stock_metrics) + len(forex_metrics),
        "Avg Sharpe Ratio": avg_sharpe,
        "Portfolio VaR": portfolio_var,
        "Best Stock": best_sharpe_row["Symbol"],
        "Worst Stock": worst_sharpe_row["Symbol"],
        "Most Volatile Forex": most_vol_fx["Pair"]
    }
    
    return summary
