#!/usr/bin/env python3
"""
Script to create an admin user in the database.
Usage: python create_admin.py <username> <password>
"""

import sqlite3
import os
import sys
from datetime import datetime

# Path to database
DB_PATH = os.path.join('data', 'app.db')

def create_admin(username, password):
    """Create an admin user in the database."""
    if not username or not password:
        print("Error: Username and password are required")
        return False
    
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        print("Please make sure you run this script from the project root directory.")
        return False
    
    try:
        conn = sqlite3.connect(DB_PATH)
        
        # Check if user already exists
        cur = conn.execute('SELECT username FROM users WHERE username = ?', (username.lower(),))
        existing = cur.fetchone()
        
        if existing:
            print(f"Error: Username '{username}' already exists!")
            conn.close()
            return False
        
        # Insert admin user
        conn.execute(
            'INSERT INTO users (username, password, role, created_at) VALUES (?, ?, ?, ?)',
            (username.lower(), password, 'admin', datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
        
        print("=" * 70)
        print("ADMIN USER CREATED SUCCESSFULLY!")
        print("=" * 70)
        print(f"Username: {username}")
        print(f"Password: {password}")
        print(f"Role:     admin")
        print("=" * 70)
        print()
        print("You can now log in with these credentials to access the Admin Dashboard.")
        return True
        
    except Exception as e:
        print(f"Error creating admin user: {e}")
        return False

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python create_admin.py <username> <password>")
        print()
        print("Example:")
        print("  python create_admin.py admin mypassword123")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    if create_admin(username, password):
        sys.exit(0)
    else:
        sys.exit(1)

