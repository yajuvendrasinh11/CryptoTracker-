"""
Remove Duplicate Cryptocurrencies Script
Inspects the database for duplicate symbols and removes them.
"""

from app import app, db
from models import Crypto
from sqlalchemy import func

with app.app_context():
    print("Checking for duplicate cryptocurrencies...")
    
    # Fetch all cryptos
    cryptos = Crypto.query.all()
    print(f"Total entries: {len(cryptos)}")
    
    seen_symbols = {}
    duplicates = []
    
    for c in cryptos:
        # Normalize symbol for comparison (strip whitespace, uppercase)
        clean_symbol = c.symbol.strip().upper()
        
        if clean_symbol in seen_symbols:
            duplicates.append(c)
            print(f"Found duplicate: ID {c.id} - {c.symbol} (Duplicate of ID {seen_symbols[clean_symbol]})")
        else:
            seen_symbols[clean_symbol] = c.id
            
    if duplicates:
        print(f"\nFound {len(duplicates)} duplicates. Removing...")
        for d in duplicates:
            db.session.delete(d)
        db.session.commit()
        print("Duplicates removed successfully.")
    else:
        print("\nNo duplicates found based on normalized symbols.")
        
    # Verify current list
    print("\nCurrent Cryptocurrencies:")
    final_list = Crypto.query.all()
    for c in final_list:
        print(f"- {c.id}: {c.symbol} ({c.name})")
