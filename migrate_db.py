"""
Smart Database Migration Script
Handles both fresh installations and existing databases
"""

from app import app, db
from models import (User, UserActivity, Crypto, DataSource, APIError, 
                   ModelPerformance, ModelConfig, BackupSchedule, SystemSettings, SystemLog)
import sqlite3
import os
from datetime import datetime

def table_exists(cursor, table_name):
    """Check if a table exists in the database"""
    cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}'")
    return cursor.fetchone() is not None

def column_exists(cursor, table_name, column_name):
    """Check if a column exists in a table"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns

def migrate_database():
    with app.app_context():
        print("Starting database migration...")
        print("="*60)
        
        try:
            db_path = 'crypto.db'
            db_exists = os.path.exists(db_path)
            
            if not db_exists:
                print("Fresh installation detected - creating new database...")
                db.create_all()
                print("All tables created successfully!")
            else:
                print("Existing database detected - updating schema...")
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Update User table if it exists
                if table_exists(cursor, 'user'):
                    print("\nUpdating User table...")
                    user_columns = [
                        ("role", "VARCHAR(20) DEFAULT 'user'"),
                        ("is_blocked", "BOOLEAN DEFAULT 0"),
                        ("is_approved", "BOOLEAN DEFAULT 1"),
                        ("last_activity", "DATETIME"),
                        ("created_at", "DATETIME")
                    ]
                    
                    for col_name, col_type in user_columns:
                        if not column_exists(cursor, 'user', col_name):
                            cursor.execute(f"ALTER TABLE user ADD COLUMN {col_name} {col_type}")
                            print(f"  + Added column: {col_name}")
                        else:
                            print(f"  - Column {col_name} already exists")
                
                # Update Crypto table if it exists
                if table_exists(cursor, 'crypto'):
                    print("\nUpdating Crypto table...")
                    crypto_columns = [
                        ("is_active", "BOOLEAN DEFAULT 1"),
                        ("added_at", "DATETIME")
                    ]
                    
                    for col_name, col_type in crypto_columns:
                        if not column_exists(cursor, 'crypto', col_name):
                            cursor.execute(f"ALTER TABLE crypto ADD COLUMN {col_name} {col_type}")
                            print(f"  + Added column: {col_name}")
                        else:
                            print(f"  - Column {col_name} already exists")
                
                # Update SystemSettings table if it exists
                if table_exists(cursor, 'system_settings'):
                    print("\nUpdating SystemSettings table...")
                    settings_columns = [
                        ("missing_value_strategy", "VARCHAR(20) DEFAULT 'forward_fill'"),
                        ("outlier_detection", "VARCHAR(20) DEFAULT 'iqr'"),
                        ("normalization_method", "VARCHAR(20) DEFAULT 'minmax'"),
                        ("sentiment_sources", "TEXT"),
                        ("chart_update_frequency", "INTEGER DEFAULT 5"),
                        ("default_chart_type", "VARCHAR(20) DEFAULT 'candlestick'"),
                        ("session_timeout", "INTEGER DEFAULT 3600"),
                        ("max_login_attempts", "INTEGER DEFAULT 5")
                    ]
                    
                    for col_name, col_type in settings_columns:
                        if not column_exists(cursor, 'system_settings', col_name):
                            cursor.execute(f"ALTER TABLE system_settings ADD COLUMN {col_name} {col_type}")
                            print(f"  + Added column: {col_name}")
                        else:
                            print(f"  - Column {col_name} already exists")
                
                conn.commit()
                conn.close()
                
                print("\nCreating new tables...")
                db.create_all()
                print("New tables created successfully!")
            
            print("\n" + "="*60)
            print("Initializing default data...")
            print("="*60)
            
            # Initialize default model configurations
            models = ['ARIMA', 'LSTM', 'Prophet']
            for model_name in models:
                existing = ModelConfig.query.filter_by(model_name=model_name).first()
                if not existing:
                    config = ModelConfig(
                        model_name=model_name,
                        is_enabled=True,
                        hyperparameters='{}',
                        version=1
                    )
                    db.session.add(config)
                    print(f"  + Added model config: {model_name}")
            
            # Initialize default backup schedule
            existing_schedule = BackupSchedule.query.first()
            if not existing_schedule:
                schedule = BackupSchedule(
                    frequency='daily',
                    is_active=True,
                    retention_days=30
                )
                db.session.add(schedule)
                print("  + Added default backup schedule")
            
            # Update existing users with default values for new fields
            if db_exists:
                users = User.query.all()
                for user in users:
                    updated = False
                    if not user.role:
                        user.role = 'admin' if user.is_admin else 'user'
                        updated = True
                    if user.is_blocked is None:
                        user.is_blocked = False
                        updated = True
                    if user.is_approved is None:
                        user.is_approved = True
                        updated = True
                    if not user.last_activity:
                        user.last_activity = datetime.utcnow()
                        updated = True
                    if not user.created_at:
                        user.created_at = datetime.utcnow()
                        updated = True
                    if updated:
                        print(f"  + Updated user: {user.username}")
            
            db.session.commit()
            
            print("\n" + "="*60)
            print("MIGRATION COMPLETED SUCCESSFULLY!")
            print("="*60)
            print(f"Users: {User.query.count()}")
            print(f"Cryptocurrencies: {Crypto.query.count()}")
            print(f"Data Sources: {DataSource.query.count()}")
            print(f"Model Configs: {ModelConfig.query.count()}")
            print(f"Backup Schedules: {BackupSchedule.query.count()}")
            print("="*60)
            print("\nNext step: Run 'python app.py' to start the application")
            
        except Exception as e:
            print(f"\nERROR: Migration failed!")
            print(f"Reason: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            raise

if __name__ == '__main__':
    migrate_database()
