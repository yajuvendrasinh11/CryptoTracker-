import sqlite3
import os

# Database path
db_path = os.path.join(os.getcwd(), 'instance', 'crypto.db')

def add_columns():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("Checking if columns exist...")
        cursor.execute("PRAGMA table_info(user)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if 'otp_code' not in columns:
            print("Adding otp_code column...")
            cursor.execute("ALTER TABLE user ADD COLUMN otp_code VARCHAR(6)")
        else:
            print("otp_code column already exists.")

        if 'otp_expiry' not in columns:
            print("Adding otp_expiry column...")
            cursor.execute("ALTER TABLE user ADD COLUMN otp_expiry DATETIME")
        else:
            print("otp_expiry column already exists.")
            
        conn.commit()
        print("Migration successful.")
        
    except Exception as e:
        print(f"An error occurred: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    add_columns()
