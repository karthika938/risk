import pandas as pd
import matplotlib.pyplot as plt
import os
import base64
from io import BytesIO
from jinja2 import Template

def generate_report_charts(stock_metrics, forex_metrics, price_df):
    """
    Generate charts for the report.
    Returns base64 strings of each image.
    """
    plt.style.use('ggplot')
    
    # 1. Sharpe Ratio Comparison (US vs India)
    fig, ax = plt.subplots(figsize=(8, 5))
    us_stocks = stock_metrics[stock_metrics["Asset_Type"] == "US_Stock"]
    india_stocks = stock_metrics[stock_metrics["Asset_Type"] == "India_Stock"]
    
    stock_metrics.set_index("Symbol")["Sharpe Ratio"].plot(kind='bar', color='skyblue', ax=ax)
    ax.set_title("Sharpe Ratio Comparison (US vs India)")
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    buf = BytesIO()
    plt.savefig(buf, format="png")
    sharpe_chart = base64.b64encode(buf.getvalue()).decode()
    plt.close()
    
    # 2. VaR Comparison (US vs India)
    fig, ax = plt.subplots(figsize=(8, 5))
    (stock_metrics.set_index("Symbol")["VaR 95%"] * 100).plot(kind='bar', color='salmon', ax=ax)
    ax.set_title("Value at Risk (VaR) 95% Comparison (%)")
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    buf = BytesIO()
    plt.savefig(buf, format="png")
    var_chart = base64.b64encode(buf.getvalue()).decode()
    plt.close()
    
    # 3. 5-Year Price Trend (AAPL, BK, TCS.NS, RELIANCE.NS)
    fig, ax = plt.subplots(figsize=(8, 5))
    watch_symbols = ["AAPL", "BK", "TCS.NS", "RELIANCE.NS"]
    for symbol in watch_symbols:
        symbol_df = price_df[price_df["Symbol"] == symbol].copy()
        symbol_df["Date"] = pd.to_datetime(symbol_df["Date"])
        # Normalize to 100 to compare
        if not symbol_df.empty:
            norm_close = (symbol_df["Close"] / symbol_df["Close"].iloc[0]) * 100
            ax.plot(symbol_df["Date"], norm_close, label=symbol)
            
    ax.set_title("5-Year Price Level (Normalized to 100)")
    ax.legend()
    plt.tight_layout()
    buf = BytesIO()
    plt.savefig(buf, format="png")
    trend_chart = base64.b64encode(buf.getvalue()).decode()
    plt.close()
    
    # 4. Forex Volatility Comparison
    fig, ax = plt.subplots(figsize=(8, 5))
    (forex_metrics.set_index("Pair")["Volatility"] * 100).plot(kind='bar', color='green', ax=ax)
    ax.set_title("Forex Pairs Volatility Comparison (%)")
    plt.tight_layout()
    buf = BytesIO()
    plt.savefig(buf, format="png")
    forex_chart = base64.b64encode(buf.getvalue()).decode()
    plt.close()
    
    return sharpe_chart, var_chart, trend_chart, forex_chart

def create_html_report(portfolio_summary, stock_metrics, forex_metrics, cleaning_stats, price_df, output_path="reports/report.html"):
    """
    Main HTML report creation logic.
    """
    charts = generate_report_charts(stock_metrics, forex_metrics, price_df)
    
    # Split stock metrics for separate tables
    us_stocks_m = stock_metrics[stock_metrics["Asset_Type"] == "US_Stock"]
    india_stocks_m = stock_metrics[stock_metrics["Asset_Type"] == "India_Stock"]
    
    data_quality_pct = (cleaning_stats["final"] / cleaning_stats["initial"] * 100) if cleaning_stats["initial"] > 0 else 0
    
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Quantitative Risk Analytics Report</title>
        <style>
            body { font-family: 'Inter', -apple-system, blinkmacsystemfont, 'Segoe UI', roboto, sans-serif; background: #f8fafc; color: #1e293b; padding: 40px; margin: 0; }
            .container { max-width: 1200px; margin: auto; }
            h1, h2, h3 { color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 12px; margin-top: 50px; font-weight: 700; }
            .summary-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin-bottom: 40px; }
            .card { background: #ffffff; padding: 25px; border-radius: 12px; border: 1px solid #e2e8f0; text-align: center; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }
            .card .val { font-size: 32px; font-weight: 800; color: #2563eb; display: block; margin-top: 8px; }
            table { width: 100%; border-collapse: separate; border-spacing: 0; background: #ffffff; margin: 24px 0; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0; }
            th { background: #0f172a; color: white; padding: 14px; text-align: left; font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; }
            td { padding: 14px; border-bottom: 1px solid #f1f5f9; font-size: 14px; }
            tr:last-child td { border-bottom: none; }
            tr:hover { background: #f8fafc; }
            .signal-safe { color: #059669; font-weight: 600; background: #ecfdf5; padding: 4px 12px; border-radius: 9999px; }
            .signal-watch { color: #d97706; font-weight: 600; background: #fffbeb; padding: 4px 12px; border-radius: 9999px; }
            .signal-risky { color: #dc2626; font-weight: 600; background: #fef2f2; padding: 4px 12px; border-radius: 9999px; }
            .charts-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 32px; margin-top: 40px; }
            .chart-box { background: #ffffff; padding: 20px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }
            .chart-box img { width: 100%; border-radius: 4px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 style="text-align:center; color: #60a5fa;">Financial Risk Metrics Portfolio Analysis</h1>
            
            <div class="summary-grid">
                <div class="card">Total Assets Tracked<span class="val">{{ portfolio_summary['Total Assets'] }}</span></div>
                <div class="card">Portfolio Avg Sharpe<span class="val">{{ "%.2f"|format(portfolio_summary['Avg Sharpe Ratio']) }}</span></div>
                <div class="card">Portfolio VaR (95%)<span class="val">{{ "%.2f"|format(portfolio_summary['Portfolio VaR'] * 100) }}%</span></div>
                <div class="card">Data Quality Score<span class="val">{{ "%.2f"|format(data_quality_pct) }}%</span></div>
                <div class="card">Best Performing Stock<span class="val">{{ portfolio_summary['Best Stock'] }}</span></div>
                <div class="card">Worst Performing Stock<span class="val">{{ portfolio_summary['Worst Stock'] }}</span></div>
            </div>

            <h2>Section 1: ETL Pipeline Status</h2>
            <table>
                <thead><tr><th>Asset Table</th><th>Total Rows Extracted</th><th>Clean Rows Loaded</th><th>Health</th></tr></thead>
                <tbody>
                    <tr><td>US Stocks</td><td>{{ cleaning_stats.initial }}</td><td>{{ us_stocks_m|length }} Assets</td><td>Healthy</td></tr>
                    <tr><td>India Stocks</td><td>Included in ETL</td><td>{{ india_stocks_m|length }} Assets</td><td>Healthy</td></tr>
                    <tr><td>Forex Pairs</td><td>Included in ETL</td><td>{{ forex_metrics|length }} Assets</td><td>Steady</td></tr>
                </tbody>
            </table>

            <h2>Section 2: US Stocks Performance Table</h2>
            <table>
                <thead><tr><th>Symbol</th><th>Avg Close</th><th>Return (%)</th><th>Sharpe Ratio</th><th>VaR (95%)</th><th>Volatility</th><th>Max Drawdown</th><th>Signal</th></tr></thead>
                <tbody>
                    {% for _, row in us_stocks_m.iterrows() %}
                    <tr>
                        <td>{{ row['Symbol'] }}</td><td>${{ "%.2f"|format(row['Avg Close']) }}</td><td>{{ "%.4f"|format(row['Daily Return']*100) }}%</td>
                        <td>{{ "%.2f"|format(row['Sharpe Ratio']) }}</td><td>{{ "%.2f"|format(row['VaR 95%']*100) }}%</td>
                        <td>{{ "%.2f"|format(row['Volatility']*100) }}%</td><td>{{ "%.2f"|format(row['Max Drawdown']*100) }}%</td>
                        <td class="signal-{{ row['Signal']|lower }}">{{ row['Signal'] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>

            <h2>Section 3: India Stocks Performance Table</h2>
            <table>
                <thead><tr><th>Symbol</th><th>Avg Price</th><th>Return (%)</th><th>Sharpe Ratio</th><th>VaR (95%)</th><th>Volatility</th><th>Max Drawdown</th><th>Signal</th></tr></thead>
                <tbody>
                    {% for _, row in india_stocks_m.iterrows() %}
                    <tr>
                        <td>{{ row['Symbol'] }}</td><td>₹{{ "%.2f"|format(row['Avg Close']) }}</td><td>{{ "%.4f"|format(row['Daily Return']*100) }}%</td>
                        <td>{{ "%.2f"|format(row['Sharpe Ratio']) }}</td><td>{{ "%.2f"|format(row['VaR 95%']*100) }}%</td>
                        <td>{{ "%.2f"|format(row['Volatility']*100) }}%</td><td>{{ "%.2f"|format(row['Max Drawdown']*100) }}%</td>
                        <td class="signal-{{ row['Signal']|lower }}">{{ row['Signal'] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>

            <h2>Section 4: Forex Trend Analysis</h2>
            <table>
                <thead><tr><th>Pair</th><th>Avg Rate</th><th>Volatility (Ann)</th><th>200-Day MA</th><th>Trend Direction</th></tr></thead>
                <tbody>
                    {% for _, row in forex_metrics.iterrows() %}
                    <tr>
                        <td>{{ row['Pair'] }}</td><td>{{ "%.4f"|format(row['Avg Rate']) }}</td><td>{{ "%.2f"|format(row['Volatility']*100) }}%</td>
                        <td>{{ "%.4f"|format(row['200-Day MA']) }}</td><td>{{ row['Trend Direction'] }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>

            <h2>Section 5: Visual Performance Analytics</h2>
            <div class="charts-grid">
                <div class="chart-box"><img src="data:image/png;base64,{{ charts[0] }}"></div>
                <div class="chart-box"><img src="data:image/png;base64,{{ charts[1] }}"></div>
                <div class="chart-box"><img src="data:image/png;base64,{{ charts[2] }}"></div>
                <div class="chart-box"><img src="data:image/png;base64,{{ charts[3] }}"></div>
            </div>

            <h2>Section 6: Data Quality Log</h2>
            <p>Overall cleanup metrics applied to the dataset pipeline.</p>
            <table>
                <thead><tr><th>Total Extracted</th><th>Cleaned Rows</th><th>Dropped</th><th>Final Match Score</th></tr></thead>
                <tbody>
                    <tr><td>{{ cleaning_stats.initial }}</td><td>{{ cleaning_stats.final }}</td><td>{{ cleaning_stats.initial - cleaning_stats.final }}</td><td>{{ "%.2f"|format(data_quality_pct) }}%</td></tr>
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """
    
    template = Template(html_template)
    rendered_html = template.render(
        portfolio_summary=portfolio_summary,
        stock_metrics=stock_metrics,
        us_stocks_m=us_stocks_m,
        india_stocks_m=india_stocks_m,
        forex_metrics=forex_metrics,
        cleaning_stats=cleaning_stats,
        data_quality_pct=data_quality_pct,
        charts=charts
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(rendered_html)
    print(f"  ✅ Report generated: {output_path}")

if __name__ == "__main__":
    pass
