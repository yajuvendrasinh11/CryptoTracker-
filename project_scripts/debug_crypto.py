
import yfinance as yf

symbols = [
    "BTC", "BTC-USD"
]



for symbol in symbols:
    print(f"\nChecking {symbol}...")
    try:
        ticker = yf.Ticker(symbol)
        
        # Check info
        info = ticker.info
        print(f"Info Name: {info.get('name')}")
        print(f"Regular Market Price: {info.get('regularMarketPrice')}")
        
        # Check fast_info
        fast_info = ticker.fast_info
        print(f"Fast Info Last Price: {fast_info.last_price}")
        
        # Check history
        hist = ticker.history(period="5d")
        print(f"History (last 5 days):\n{hist.tail()}")
        
    except Exception as e:
        print(f"Error checking {symbol}: {e}")
