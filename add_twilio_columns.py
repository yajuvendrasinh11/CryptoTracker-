import sqlite3
import os

# Database path
db_path = os.path.join(os.getcwd(), 'instance', 'crypto.db')

def add_columns():
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("Checking SystemSettings table...")
        cursor.execute("PRAGMA table_info(system_settings)")
        columns = [info[1] for info in cursor.fetchall()]
        
        new_columns = {
            'twilio_account_sid': 'VARCHAR(100)',
            'twilio_auth_token': 'VARCHAR(100)',
            'twilio_phone_number': 'VARCHAR(20)'
        }
        
        for col_name, col_type in new_columns.items():
            if col_name not in columns:
                print(f"Adding {col_name} column...")
                cursor.execute(f"ALTER TABLE system_settings ADD COLUMN {col_name} {col_type}")
            else:
                print(f"{col_name} column already exists.")
            
        conn.commit()
        print("Migration successful.")
        
    except Exception as e:
        print(f"An error occurred: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    add_columns()
