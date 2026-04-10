"""
Configuration settings for Cryptocurrency Data Collector
"""

# List of cryptocurrencies to track (Yahoo Finance format)
CRYPTO_SYMBOLS = [
    "BTC-USD",   # Bitcoin
    "ETH-USD",   # Ethereum
    "BNB-USD",   # Binance Coin
    "XRP-USD",   # Ripple
    "ADA-USD",   # Cardano
    "SOL-USD",   # Solana
    "DOGE-USD",  # Dogecoin
    "DOT-USD",   # Polkadot
    "LTC-USD",   # Litecoin
    "LINK-USD",  # Chainlink
]





# Default cryptocurrency for dashboard
DEFAULT_CRYPTO = "BTC-USD"

# Historical data periods
PERIODS = {
    "1d": "1 Day",
    "5d": "5 Days",
    "1mo": "1 Month",
    "3mo": "3 Months",
    "6mo": "6 Months",
    "1y": "1 Year",
    "2y": "2 Years",
    "5y": "5 Years",
    "max": "Max"
}

# Data intervals
INTERVALS = {
    "1m": "1 Minute",
    "5m": "5 Minutes",
    "15m": "15 Minutes",
    "1h": "1 Hour",
    "1d": "1 Day",
    "1wk": "1 Week",
    "1mo": "1 Month"
}

# Data storage directory
DATA_DIR = "data"

# Flask settings
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000  # Access via http://localhost:5000
FLASK_DEBUG = True
