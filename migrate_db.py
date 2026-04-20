import sqlite3

def migrate_database():
    conn = sqlite3.connect('ridezipp.db')
    cursor = conn.cursor()
    
    try:
        # Add reward_points column to users table if it doesn't exist
        cursor.execute('ALTER TABLE users ADD COLUMN reward_points INTEGER DEFAULT 0')
        print("Added reward_points column to users table")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("reward_points column already exists")
        else:
            print(f"Error adding reward_points column: {e}")
    
    try:
        # Add status column to rides table if it doesn't exist
        cursor.execute('ALTER TABLE rides ADD COLUMN status TEXT DEFAULT "Active"')
        print("Added status column to rides table")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("status column already exists in rides table")
        else:
            print(f"Error adding status column to rides table: {e}")
    
    try:
        # Add reward_type column to rewards table if it doesn't exist
        cursor.execute('ALTER TABLE rewards ADD COLUMN reward_type TEXT DEFAULT "earned"')
        print("Added reward_type column to rewards table")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("reward_type column already exists in rewards table")
        else:
            print(f"Error adding reward_type column to rewards table: {e}")
    
    try:
        # Create reward_transactions table if it doesn't exist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reward_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                transaction_id TEXT NOT NULL,
                transaction_screenshot TEXT,
                status TEXT DEFAULT 'Completed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        print("Created reward_transactions table")
    except sqlite3.OperationalError as e:
        print(f"Error creating reward_transactions table: {e}")
    
    conn.commit()
    conn.close()
    print("Database migration completed successfully!")

if __name__ == '__main__':
    migrate_database()
