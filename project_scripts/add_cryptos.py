"""
Add New Cryptocurrencies Script
Run this to add the new cryptocurrencies from config.py to the database
"""

from app import app, db
from models import Crypto
from config import CRYPTO_SYMBOLS

with app.app_context():
    print("Checking for new cryptocurrencies...")
    
    existing_cryptos = {c.symbol for c in Crypto.query.all()}
    print(f"Current database has {len(existing_cryptos)} cryptocurrencies.")
    
    added_count = 0
    for symbol in CRYPTO_SYMBOLS:
        clean_symbol = symbol.split('-')[0]  # Store 'BTC' not 'BTC-USD'
        # Check both full symbol and clean symbol just in case
        if clean_symbol not in existing_cryptos and symbol not in existing_cryptos:
            # Name mapping (simple version)
            names = {
                "MATIC": "Polygon",
                "SHIB": "Shiba Inu",
                "AVAX": "Avalanche",
                "TRX": "Tron",
                "UNI": "Uniswap",
                "ATOM": "Cosmos",
                "XLM": "Stellar",
                "BTC": "Bitcoin",
                "ETH": "Ethereum",
                "BNB": "Binance Coin",
                "XRP": "Ripple",
                "ADA": "Cardano",
                "SOL": "Solana",
                "DOGE": "Dogecoin",
                "DOT": "Polkadot",
                "LTC": "Litecoin",
                "LINK": "Chainlink"
            }
            name = names.get(clean_symbol, clean_symbol)
            
            print(f"Adding new crypto: {clean_symbol} ({name})")
            new_crypto = Crypto(symbol=clean_symbol, name=name)
            db.session.add(new_crypto)
            added_count += 1
    
    if added_count > 0:
        db.session.commit()
        print(f"Successfully added {added_count} new cryptocurrencies to the database.")
    else:

        print("No new cryptocurrencies to add.")
        
    print("\nVerifying all cryptos in DB:")
    for c in Crypto.query.all():
        print(f"- {c.symbol}: {c.name}")
