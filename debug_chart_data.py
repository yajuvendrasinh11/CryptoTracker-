import yfinance as yf
import pandas as pd
import json
import plotly.graph_objects as go
from plotly.utils import PlotlyJSONEncoder

symbol = "ADA-USD"
ticker = yf.Ticker(symbol)
df = ticker.history(period="1y", interval="1d")
df.reset_index(inplace=True)

print(f"Columns: {df.columns.tolist()}")
print(f"Head:\n{df.head()}")
print(f"Tail:\n{df.tail()}")

# Check for NaNs
print(f"NaNs:\n{df.isna().sum()}")

# Try to create a candlestick chart and see the JSON
fig = go.Figure(data=[go.Candlestick(x=df['Date'],
                open=df['Open'],
                high=df['High'],
                low=df['Low'],
                close=df['Close'])])

chart_json = json.dumps(fig, cls=PlotlyJSONEncoder)
print(f"JSON snippet (first 500 chars): {chart_json[:500]}")
