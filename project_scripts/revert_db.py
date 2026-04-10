"""
Revert Database Script
Removes cryptocurrencies from the database that are no longer in config.py
"""

from app import app, db
from models import Crypto
from config import CRYPTO_SYMBOLS

with app.app_context():
    print("Reverting database to match config...")
    
    # Get symbols from config
    config_symbols = set(CRYPTO_SYMBOLS)
    
    # Get all cryptos from DB
    all_cryptos = Crypto.query.all()
    
    removed_count = 0
    for crypto in all_cryptos:
        if crypto.symbol not in config_symbols:
            print(f"Removing: {crypto.symbol} ({crypto.name})")
            db.session.delete(crypto)
            removed_count += 1
            
    if removed_count > 0:
        db.session.commit()
        print(f"Successfully removed {removed_count} cryptocurrencies.")
    else:
        print("No cryptocurrencies to remove. Database matches config.")
        
    print("\nCurrent Cryptocurrencies in DB:")
    for c in Crypto.query.all():
        print(f"- {c.symbol}")
