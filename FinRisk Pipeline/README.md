# Financial Data Pipeline with Quantitative Risk Analytics (v2.0-Scalable)

A professional-grade, multi-asset financial data pipeline integrating US Stocks, India Stocks, and Forex Pairs. The architecture is designed for scalability and depth, providing quantitative risk metrics like Sharpe Ratio, VaR (95%), Max Drawdown, and Trend Direction.

## Features
- **ETL Pipeline**: Extracts 20 stocks + 4 forex pairs (~35k rows) using `yfinance`.
- **Advanced Analytics**: Risk metric calculations including Portfolio level summaries.
- **Reporting**: Professional-grade HTML report with 7 analytical sections.
- **Interactive Dashboard**: Full Streamlit implementation for drill-down exploration.
- **Scalability**: Designed with chunked processing for large datasets.

## Project Structure
```bash
financial_pipeline/
├── data/
│   ├── raw/               # Raw downloaded CSV files
│   └── cleaned/           # Cleaned CSV files (Assets tagged)
├── etl/
│   └── pipeline.py        # Chunked Extraction, Transform, Load
├── analytics/
│   └── risk_metrics.py    # Quant models (VaR, Sharpe, Trend)
├── database/
│   └── market.db          # 3-Table SQLite database
├── dashboard/
│   └── app.py             # Streamlit Interactive Dashboard
├── reports/
│   └── report.html        # Multi-section HTML report
├── main.py                # Main project orchestrator
├── requirements.txt
└── README.md
```

## Setup Instructions

1.  **Clone / Copy this repository**:
    Navigate to the project root directory.

2.  **Install Dependencies**:
    Standard Python 3.9+ environment recommended.
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the Pipeline**:
    Execute the orchestrator to fetch data, perform analytics, and generate the report.
    ```bash
    python main.py
    ```

4.  **View Results**:
    - Open `reports/report.html` for the executive summary.
    - Launch the dashboard for interactive data exploration:
      ```bash
      streamlit run dashboard/app.py
      ```

## Architecture Diagram

[Raw Data (yfinance)] 
      |
      V
[ETL Pipeline (pipeline.py)] -> [Chunked CSV Storage (data/raw)]
      |
      V
[Clean & Feature Engineering] -> [Standardized CSV/SQL (market.db)]
      |
      V
[Quantitative Models (risk_metrics.py)] 
      |
      |-----------> [Executive HTML Report (generator.py)]
      |-----------> [Interactive Dashboard (Streamlit)]

## Scalability Guide

This implementation provides a foundational baseline. For production-grade large-scale operations:
1.  **Database Migration**: Migrate SQLite to **PostgreSQL** or **TimeScaleDB** to handle high write concurrency.
2.  **Execution Scaling**: Use **Apache Spark** (via PySpark) to replace Pandas for datasets exceeding memory constraints (100M+ rows).
3.  **Real-Time Integration**: Replace `yfinance` polling with **Kafka** or **AWS Kinesis** for low-latency streaming updates.
4.  **Reporting**: Move to **PowerBI** or **Tableau** for more robust enterprise-wide dashboarding.

---
*Created for Quantitative Finance and Risk Management analysts.*
