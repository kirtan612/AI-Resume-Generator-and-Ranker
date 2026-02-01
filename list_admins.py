#!/usr/bin/env python3
"""
Script to list all admin users and their credentials from the database.
Run this script to see admin usernames and passwords.
"""

import sqlite3
import os
import sys

# Path to database
DB_PATH = os.path.join('data', 'app.db')

if not os.path.exists(DB_PATH):
    print(f"Database not found at {DB_PATH}")
    print("Please make sure you run this script from the project root directory.")
    sys.exit(1)

try:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    # Get all admin users
    cur = conn.execute('SELECT username, password, role, created_at FROM users WHERE role = ? ORDER BY created_at DESC', ('admin',))
    admins = cur.fetchall()
    conn.close()
    
    if admins:
        print("=" * 70)
        print("ADMIN USERS IN DATABASE")
        print("=" * 70)
        print()
        
        for i, admin in enumerate(admins, 1):
            print(f"Admin #{i}:")
            print(f"  Username: {admin['username']}")
            print(f"  Password: {admin['password']}")
            print(f"  Role:     {admin['role']}")
            print(f"  Created:  {admin['created_at']}")
            print("-" * 70)
            print()
    else:
        print("=" * 70)
        print("NO ADMIN USERS FOUND IN DATABASE")
        print("=" * 70)
        print()
        print("To create an admin account:")
        print("1. Go to the login page")
        print("2. Click 'Register'")
        print("3. Select role: 'admin'")
        print("4. Enter your desired username and password")
        print()
        
        # Also show all users
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.execute('SELECT username, role FROM users ORDER BY role, username')
        all_users = cur.fetchall()
        conn.close()
        
        if all_users:
            print("Current users in database:")
            for user in all_users:
                print(f"  - {user['username']} ({user['role']})")
        
except Exception as e:
    print(f"Error reading database: {e}")
    sys.exit(1)

