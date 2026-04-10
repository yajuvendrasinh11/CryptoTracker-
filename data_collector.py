"""
Cryptocurrency Data Collector
Extracts real-time and historical data from Yahoo Finance
"""

import os
import yfinance as yf
import pandas as pd
from datetime import datetime
from config import CRYPTO_SYMBOLS, DATA_DIR, PERIODS


class CryptoDataCollector:
    """
    A class to collect cryptocurrency data from Yahoo Finance
    """
    
    def __init__(self, symbol: str = "BTC-USD"):
        """
        Initialize the collector with a cryptocurrency symbol
        
        Args:
            symbol: Cryptocurrency symbol (e.g., 'BTC-USD')
        """
        self.symbol = symbol
        self.ticker = yf.Ticker(symbol)
        self._ensure_data_dir()
    
    def _ensure_data_dir(self):
        """Create data directory if it doesn't exist"""
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)
    
    def get_realtime_data(self) -> dict:
        """
        Get real-time/current cryptocurrency data
        
        Returns:
            Dictionary containing current price and info
        """
        try:
            info = self.ticker.info
            
            # Get fast info for current price
            fast_info = self.ticker.fast_info
            
            return {
                "symbol": self.symbol,
                "name": info.get("name", self.symbol),
                "current_price": fast_info.get("last_price", info.get("regularMarketPrice", 0)),
                "previous_close": fast_info.get("previous_close", info.get("previousClose", 0)),
                "open": fast_info.get("open", info.get("regularMarketOpen", 0)),
                "day_high": fast_info.get("day_high", info.get("dayHigh", 0)),
                "day_low": fast_info.get("day_low", info.get("dayLow", 0)),
                "volume": info.get("volume24Hr", info.get("volume", 0)),
                "market_cap": info.get("marketCap", 0),
                "circulating_supply": info.get("circulatingSupply", 0),
                "fifty_two_week_high": fast_info.get("year_high", info.get("fiftyTwoWeekHigh", 0)),
                "fifty_two_week_low": fast_info.get("year_low", info.get("fiftyTwoWeekLow", 0)),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            print(f"Error fetching real-time data: {e}")
            return {"symbol": self.symbol, "error": str(e)}
    
    def get_historical_data(self, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """
        Get historical OHLCV data
        
        Args:
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
            interval: Data interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)
        
        Returns:
            DataFrame with OHLCV data
        """
        try:
            df = self.ticker.history(period=period, interval=interval)
            df.reset_index(inplace=True)
            
            # Rename columns for consistency
            if 'Date' in df.columns:
                df.rename(columns={'Date': 'Datetime'}, inplace=True)
            
            return df
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return pd.DataFrame()
    
    def get_historical_data_by_dates(self, start_date: str, end_date: str = None, interval: str = "1d") -> pd.DataFrame:
        """
        Get historical data between specific dates
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD), defaults to today
            interval: Data interval
        
        Returns:
            DataFrame with OHLCV data
        """
        try:
            if end_date is None:
                end_date = datetime.now().strftime("%Y-%m-%d")
            
            df = self.ticker.history(start=start_date, end=end_date, interval=interval)
            df.reset_index(inplace=True)
            
            if 'Date' in df.columns:
                df.rename(columns={'Date': 'Datetime'}, inplace=True)
            
            return df
        except Exception as e:
            print(f"Error fetching historical data by dates: {e}")
            return pd.DataFrame()
    
    def save_to_csv(self, df: pd.DataFrame, filename: str = None) -> str:
        """
        Save DataFrame to CSV file
        
        Args:
            df: DataFrame to save
            filename: Optional filename, auto-generated if not provided
        
        Returns:
            Path to saved file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.symbol.replace('-', '_')}_{timestamp}.csv"
        
        filepath = os.path.join(DATA_DIR, filename)
        df.to_csv(filepath, index=False)
        print(f"Data saved to: {filepath}")
        return filepath
    
    def calculate_statistics(self, df: pd.DataFrame) -> dict:
        """
        Calculate key statistics from historical data
        
        Args:
            df: DataFrame with OHLCV data
        
        Returns:
            Dictionary with statistics
        """
        if df.empty:
            return {}
        
        # Convert to native Python types for JSON serialization and handle NaN
        import math

        def clean_val(val):
            if val is None or (isinstance(val, float) and math.isnan(val)):
                return 0.0
            return float(val)

        return {
            "avg_price": clean_val(df['Close'].mean()),
            "max_price": clean_val(df['Close'].max()),
            "min_price": clean_val(df['Close'].min()),
            "avg_volume": clean_val(df['Volume'].mean()),
            "total_volume": clean_val(df['Volume'].sum()),
            "price_change": clean_val(df['Close'].iloc[-1] - df['Close'].iloc[0]) if len(df) > 1 else 0.0,
            "price_change_pct": clean_val((df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0] * 100) if len(df) > 1 else 0.0,
            "volatility": clean_val(df['Close'].std()),
            "data_points": int(len(df))
        }

    def get_volatility_data(self, period="1y", window=30):
        """
        Calculate rolling volatility (standard deviation of daily returns)
        """
        df = self.get_historical_data(period=period)
        if df.empty:
            return {}
            
        # Calculate daily returns
        df['Returns'] = df['Close'].pct_change()
        
        # Calculate rolling volatility (annualized)
        df['Volatility'] = df['Returns'].rolling(window=window).std() * (252 ** 0.5) * 100
        
        # Drop NaNs
        df = df.dropna()
        
        return {
            "dates": df['Datetime'].dt.strftime('%Y-%m-%d').tolist(),
            "volatility": df['Volatility'].tolist(),
            "prices": df['Close'].tolist(),
            "current_volatility": df['Volatility'].iloc[-1] if not df.empty else 0
        }


def collect_all_cryptos(period: str = "1y", save_csv: bool = True):
    """
    Collect data for all configured cryptocurrencies
    
    Args:
        period: Data period
        save_csv: Whether to save data to CSV files
    """
    print("=" * 60)
    print("CRYPTOCURRENCY DATA COLLECTION")
    print("=" * 60)
    
    for symbol in CRYPTO_SYMBOLS:
        print(f"\nCollecting data for {symbol}...")
        collector = CryptoDataCollector(symbol)
        
        # Get real-time data
        realtime = collector.get_realtime_data()
        if "error" not in realtime:
            print(f"  Current Price: ${realtime['current_price']:,.2f}")
            print(f"  24h High: ${realtime['day_high']:,.2f}")
            print(f"  24h Low: ${realtime['day_low']:,.2f}")
        
        # Get historical data
        historical = collector.get_historical_data(period=period)
        if not historical.empty:
            print(f"  Historical data points: {len(historical)}")
            
            # Calculate statistics
            stats = collector.calculate_statistics(historical)
            print(f"  Price Change ({period}): {stats['price_change_pct']:.2f}%")
            
            # Save to CSV
            if save_csv:
                collector.save_to_csv(historical)
    
    print("\n" + "=" * 60)
    print("Data collection complete!")
    print("=" * 60)




def calculate_correlation_matrix(symbols, period='1y'):
    """
    Calculate correlation matrix for multiple cryptocurrencies
    """
    data = {}
    
    for symbol in symbols:
        try:
            collector = CryptoDataCollector(symbol)
            df = collector.get_historical_data(period=period)
            if not df.empty:
                # Use Close price for correlation
                 data[symbol] = df.set_index('Datetime')['Close']
        except Exception as e:
            print(f"Error fetching data for correlation {symbol}: {e}")
            
    if not data:
        return {}
        
    # Create DataFrame from dict
    combined_df = pd.DataFrame(data)
    
    # Calculate correlation matrix
    corr_matrix = combined_df.corr()
    
    # Format for Heatmap
    z_values = corr_matrix.values.tolist()
    x_labels = corr_matrix.columns.tolist()
    y_labels = corr_matrix.index.tolist()
    
    return {
        "z": z_values,
        "x": x_labels,
        "y": y_labels
    }

if __name__ == "__main__":
    # Collect data for BTC-USD specifically (matching the Yahoo Finance link provided)
    print("\n[*] Collecting BTC-USD Data (from Yahoo Finance)")
    print("-" * 50)
    
    btc_collector = CryptoDataCollector("BTC-USD")
    
    # Get real-time data
    print("\n[REAL-TIME DATA]")
    realtime_data = btc_collector.get_realtime_data()
    for key, value in realtime_data.items():
        if isinstance(value, (int, float)) and value > 0:
            print(f"  {key}: ${value:,.2f}" if 'price' in key.lower() or 'high' in key.lower() or 'low' in key.lower() or 'close' in key.lower() else f"  {key}: {value:,.2f}")
        else:
            print(f"  {key}: {value}")
    
    # Get historical data (max period to match the Yahoo Finance link)
    print("\n[HISTORICAL DATA - Max Period]")
    historical_data = btc_collector.get_historical_data(period="max", interval="1d")
    
    if not historical_data.empty:
        print(f"  Total Records: {len(historical_data)}")
        print(f"  Date Range: {historical_data['Datetime'].iloc[0]} to {historical_data['Datetime'].iloc[-1]}")
        print(f"\n  First 5 records:")
        print(historical_data.head().to_string(index=False))
        print(f"\n  Last 5 records:")
        print(historical_data.tail().to_string(index=False))
        
        # Save to CSV
        filepath = btc_collector.save_to_csv(historical_data)
        
        # Calculate and display statistics
        stats = btc_collector.calculate_statistics(historical_data)
        print("\n[STATISTICS]")
        print(f"  Average Price: ${stats['avg_price']:,.2f}")
        print(f"  Highest Price: ${stats['max_price']:,.2f}")
        print(f"  Lowest Price: ${stats['min_price']:,.2f}")
        print(f"  Price Change: ${stats['price_change']:,.2f} ({stats['price_change_pct']:.2f}%)")
        print(f"  Volatility (Std Dev): ${stats['volatility']:,.2f}")
    
    print("\n[SUCCESS] Data collection complete!")
    
    # Also collect all other cryptocurrencies
    print("\n" + "=" * 60)
    print("Collecting data for all configured cryptocurrencies...")
    collect_all_cryptos(period="1y", save_csv=True)
