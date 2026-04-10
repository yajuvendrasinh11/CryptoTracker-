"""
Fix Database Symbols Script
Removes invalid cryptocurrency entries and adds missing ones from config.
"""

from app import app, db
from models import Crypto
from config import CRYPTO_SYMBOLS

with app.app_context():
    print("Clearing existing cryptocurrencies...")
    Crypto.query.delete()
    
    print("Populating cryptocurrencies with full symbols from config...")
    count = 0
    for symbol in CRYPTO_SYMBOLS:
        # Determine name
        name_map = {
            "BTC-USD": "Bitcoin",
            "ETH-USD": "Ethereum",
            "BNB-USD": "Binance Coin",
            "XRP-USD": "Ripple",
            "ADA-USD": "Cardano",
            "SOL-USD": "Solana",
            "DOGE-USD": "Dogecoin",
            "DOT-USD": "Polkadot",
            "LTC-USD": "Litecoin",
            "LINK-USD": "Chainlink",
            "BCH-USD": "Bitcoin Cash",
            "POL-USD": "Polygon Ecosystem Token", # In case we kept it
            "SHIB-USD": "Shiba Inu",
            "AVAX-USD": "Avalanche",
            "TRX-USD": "Tron",
            "UNI7083-USD": "Uniswap",
            "ATOM-USD": "Cosmos",
            "XLM-USD": "Stellar",
            "UNI-USD": "Uniswap (Old)", # Should not be in config if replaced
        }
        
        # Fallback name generation
        name = name_map.get(symbol)
        if not name:
            clean = symbol.split('-')[0]
            name = clean
            
        print(f"Adding: {symbol} ({name})")
        new_crypto = Crypto(symbol=symbol, name=name)
        db.session.add(new_crypto)
        count += 1
        
    db.session.commit()
    print(f"Successfully repopulated database with {count} cryptocurrencies.")
    
    print("\nVerifying DB Content:")
    for c in Crypto.query.all():
        print(f"- {c.symbol}: {c.name}")


