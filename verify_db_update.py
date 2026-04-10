import sqlite3
import os

# Database path
db_path = os.path.join(os.getcwd(), 'instance', 'crypto.db')

def verify_columns():
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("Checking User table columns...")
        cursor.execute("PRAGMA table_info(user)")
        columns = [info[1] for info in cursor.fetchall()]
        
        required_columns = ['otp_code', 'otp_expiry']
        missing = [col for col in required_columns if col not in columns]
        
        if not missing:
            print("SUCCESS: All required columns (otp_code, otp_expiry) are present.")
        else:
            print(f"FAILURE: Missing columns: {missing}")
            
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    verify_columns()
