"""
Database Migration Script
Run this to update the database schema with new User fields (email, phone)
"""

from app import app, db
from models import User, Crypto

with app.app_context():
    print("Dropping all tables...")
    db.drop_all()
    
    print("Creating all tables with new schema...")
    db.create_all()
    
    print("Creating default admin user...")
    admin = User(username='admin', email='admin@cryptotracker.com')
    admin.set_password('admin123')
    admin.is_admin = True
    db.session.add(admin)
    
    print("Creating default regular user...")
    user = User(username='user', email='user@cryptotracker.com')
    user.set_password('user123')
    db.session.add(user)
    
    print("Adding default cryptocurrencies...")
    cryptos = [
        Crypto(symbol='BTC', name='Bitcoin'),
        Crypto(symbol='ETH', name='Ethereum'),
        Crypto(symbol='BNB', name='Binance Coin'),
    ]
    for crypto in cryptos:
        db.session.add(crypto)
    
    db.session.commit()
    print("Database migration completed successfully!")
    print("\nDefault users created:")
    print("  Admin: admin / admin123")
    print("  User:  user / user123")

