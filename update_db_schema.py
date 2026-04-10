from app import app, db
from models import SystemSettings

with app.app_context():
    print("Updating database schema...")
    try:
        # Create table for SystemSettings if not exists
        SystemSettings.__table__.create(db.session.bind)
        print("Created SystemSettings table.")
        
        # Create default settings if not exist
        if not SystemSettings.query.first():
            defaults = SystemSettings(
                refresh_rate=60,
                default_model='ARIMA',
                enable_cleaning=True,
                sentiment_threshold=0.2,
                enable_2fa=False,
                maintenance_mode=False
            )
            db.session.add(defaults)
            db.session.commit()
            print("Initialized default system settings.")
            
    except Exception as e:
        print(f"Error (table might already exist): {e}")
        
    print("Schema update complete.")
