#!/usr/bin/env python3
"""
PostgreSQL Database Setup Script for KMRL Document Management System

This script helps set up the PostgreSQL database for the KMRL DocFlow application.
"""

import os
import sys
import subprocess
from sqlmodel import create_engine
from sqlalchemy import text
from database import init_db, DATABASE_URL

def check_postgresql_connection():
    """Check if PostgreSQL is accessible with the configured DATABASE_URL"""
    try:
        print("🔍 Testing PostgreSQL connection...")
        engine = create_engine(DATABASE_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ Connected to PostgreSQL: {version}")
            return True
    except Exception as e:
        print(f"❌ Failed to connect to PostgreSQL: {e}")
        return False

def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    try:
        # Parse DATABASE_URL to get database name
        from urllib.parse import urlparse
        parsed = urlparse(DATABASE_URL)
        db_name = parsed.path[1:]  # Remove leading slash
        
        # Connect to postgres database to create our target database
        base_url = DATABASE_URL.replace(f"/{db_name}", "/postgres")
        engine = create_engine(base_url)
        
        with engine.connect() as conn:
            # Check if database exists
            result = conn.execute(text(
                "SELECT 1 FROM pg_database WHERE datname = :db_name"
            ), {"db_name": db_name})
            
            if not result.fetchone():
                print(f"📦 Creating database '{db_name}'...")
                conn.execute(text("COMMIT"))  # End any existing transaction
                conn.execute(text(f'CREATE DATABASE "{db_name}"'))
                print(f"✅ Database '{db_name}' created successfully!")
            else:
                print(f"✅ Database '{db_name}' already exists.")
                
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False
    return True

def setup_tables():
    """Initialize database tables"""
    try:
        print("🏗️  Setting up database tables...")
        init_db()
        print("✅ Database tables created successfully!")
        return True
    except Exception as e:
        print(f"❌ Failed to create tables: {e}")
        return False

def install_postgresql_guide():
    """Display PostgreSQL installation guide"""
    print("""
📖 PostgreSQL Installation Guide:

Windows:
1. Download PostgreSQL from: https://www.postgresql.org/download/windows/
2. Run the installer and follow the setup wizard
3. Remember the password you set for the 'postgres' user
4. Update your .env file with the correct DATABASE_URL

macOS:
1. Using Homebrew: brew install postgresql
2. Start service: brew services start postgresql
3. Create user: createuser -s postgres

Linux (Ubuntu/Debian):
1. sudo apt update
2. sudo apt install postgresql postgresql-contrib
3. sudo systemctl start postgresql
4. sudo -u postgres createuser -s your_username

Docker (All platforms):
1. docker run --name postgres-kmrl -e POSTGRES_PASSWORD=password -p 5432:5432 -d postgres:15
2. Use DATABASE_URL: postgresql://postgres:password@localhost:5432/kmrl_docs

After installation:
1. Update the DATABASE_URL in your .env file
2. Run this script again: python setup_postgres.py
""")

def main():
    print("🚇 KMRL DocFlow - PostgreSQL Setup")
    print("=" * 40)
    
    # Check if DATABASE_URL is configured
    if "postgresql://" not in DATABASE_URL:
        print("❌ DATABASE_URL is not configured for PostgreSQL")
        print(f"Current DATABASE_URL: {DATABASE_URL}")
        print("Please update your .env file with a PostgreSQL DATABASE_URL")
        install_postgresql_guide()
        return
    
    print(f"📡 Using DATABASE_URL: {DATABASE_URL}")
    
    # Test PostgreSQL connection
    if not check_postgresql_connection():
        print("\n💡 PostgreSQL is not accessible. Please ensure:")
        print("1. PostgreSQL is installed and running")
        print("2. DATABASE_URL in .env file is correct")
        print("3. Database user has proper permissions")
        install_postgresql_guide()
        return
    
    # Create database if needed
    if not create_database_if_not_exists():
        return
    
    # Setup tables
    if not setup_tables():
        return
    
    print("\n🎉 PostgreSQL setup completed successfully!")
    print("You can now run the application:")
    print("  python app.py              # For API server")
    print("  python desktop_app.py      # For desktop application")

if __name__ == "__main__":
    main()