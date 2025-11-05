#!/usr/bin/env python3
"""
Migration script to transfer data from SQLite to PostgreSQL
for KMRL Document Management System

Usage:
    python migrate_sqlite_to_postgres.py
"""

import os
import sys
import sqlite3
import json
from datetime import datetime
from dateutil import parser
from sqlmodel import create_engine, Session, select
from sqlalchemy import text

# Import models
from database import User, Document, ForwardHistory, DocumentAnnotation, RoutingRule

def migrate_data():
    """Migrate data from SQLite to PostgreSQL"""
    
    # SQLite database path
    sqlite_db_path = "./kmrl_docs.db"
    
    if not os.path.exists(sqlite_db_path):
        print(f"❌ SQLite database not found at: {sqlite_db_path}")
        print("Nothing to migrate.")
        return True
    
    print("🔄 Starting migration from SQLite to PostgreSQL...")
    
    # Connect to SQLite
    sqlite_conn = sqlite3.connect(sqlite_db_path)
    sqlite_conn.row_factory = sqlite3.Row  # Enable column access by name
    
    # Connect to PostgreSQL
    postgres_url = os.getenv("DATABASE_URL", "postgresql://postgres:ajaykumar@localhost:5432/kmrl_docs")
    postgres_engine = create_engine(postgres_url)
    
    try:
        with Session(postgres_engine) as pg_session:
            # Migrate Users
            print("👥 Migrating users...")
            cursor = sqlite_conn.execute("SELECT * FROM user")
            user_count = 0
            for row in cursor:
                # Check if user already exists
                existing_user = pg_session.exec(
                    select(User).where(User.email == row['email'])
                ).first()
                
                if not existing_user:
                    user = User(
                        name=row['name'],
                        email=row['email'],
                        password_hash=row['password_hash'],
                        department=row['department'],
                        role=row['role'],
                        created_at=datetime.fromisoformat(row['created_at'].replace('Z', '+00:00')) if row['created_at'] else datetime.utcnow()
                    )
                    pg_session.add(user)
                    user_count += 1
            
            pg_session.commit()
            print(f"✅ Migrated {user_count} users")
            
            # Migrate Documents
            print("📄 Migrating documents...")
            cursor = sqlite_conn.execute("SELECT * FROM document")
            doc_count = 0
            for r in cursor:
                row = dict(r)

                # Parse receiving_departments JSON
                receiving_departments = row.get('receiving_departments')
                if isinstance(receiving_departments, str):
                    try:
                        receiving_departments = json.loads(receiving_departments)
                        if not isinstance(receiving_departments, list):
                            receiving_departments = [receiving_departments]
                    except (json.JSONDecodeError, TypeError):
                        receiving_departments = [receiving_departments]

                created_at = (
                    datetime.fromisoformat(row['created_at'].replace('Z', '+00:00'))
                    if row.get('created_at') else datetime.utcnow()
                )

                doc = Document(
                    title=row.get('title'),
                    description=row.get('description'),
                    uploader_department=row.get('uploader_department'),
                    receiving_departments=receiving_departments,
                    file_path=row.get('file_path'),
                    file_type=row.get('file_type'),
                    file_hash=row.get('file_hash'),
                    domain=row.get('domain', 'General'),
                    document_type=row.get('document_type'),
                    classification=row.get('classification'),
                    urgency_level=row.get('urgency_level', 'medium'),
                    routing_complete=bool(row.get('routing_complete', False)),
                    created_at=created_at,
                    summary_en=row.get('summary_en'),
                    summary_ml=row.get('summary_ml')
                )
                pg_session.add(doc)
                doc_count += 1
            
            pg_session.commit()
            print(f"✅ Migrated {doc_count} documents")
            
            # Migrate Forward History
            print("📤 Migrating forward history...")
            try:
                cursor = sqlite_conn.execute("SELECT * FROM forwardhistory")
                history_count = 0
                for row in cursor:
                    history = ForwardHistory(
                        document_id=row['document_id'],
                        from_department=row['from_department'],
                        to_department=row['to_department'],
                        timestamp=datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00')) if row['timestamp'] else datetime.utcnow()
                    )
                    pg_session.add(history)
                    history_count += 1
                
                pg_session.commit()
                print(f"✅ Migrated {history_count} forward history records")
            except sqlite3.OperationalError:
                print("⚠️  Forward history table not found, skipping...")
            
            # Migrate Document Annotations
            print("📝 Migrating document annotations...")
            try:
                cursor = sqlite_conn.execute("SELECT * FROM documentannotation")
                annotation_count = 0
                for row in cursor:
                    annotation = DocumentAnnotation(
                        document_id=row['document_id'],
                        department=row['department'],
                        text=row['text'],
                        created_at=datetime.fromisoformat(row['created_at'].replace('Z', '+00:00')) if row['created_at'] else datetime.utcnow()
                    )
                    pg_session.add(annotation)
                    annotation_count += 1
                
                pg_session.commit()
                print(f"✅ Migrated {annotation_count} annotations")
            except sqlite3.OperationalError:
                print("⚠️  Document annotations table not found, skipping...")
            
            # Migrate Routing Rules
            print("🔀 Migrating routing rules...")
            try:
                cursor = sqlite_conn.execute("SELECT * FROM routingrule")
                rule_count = 0
                for r in cursor:
                    row = dict(r)
                    rule = RoutingRule(
                        department=row['department'],
                        keyword=row['keyword'],
                        target_department=row['target_department'],
                        description=row.get('description'),
                        active=bool(row.get('active', True)),
                        created_at=datetime.fromisoformat(row['created_at'].replace('Z', '+00:00')) if row['created_at'] else datetime.utcnow()
                    )
                    pg_session.add(rule)
                    rule_count += 1
                
                pg_session.commit()
                print(f"✅ Migrated {rule_count} routing rules")
            except sqlite3.OperationalError:
                print("⚠️  Routing rules table not found, skipping...")
    
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False
    finally:
        sqlite_conn.close()
    
    print("🎉 Migration completed successfully!")
    print(f"📁 Original SQLite database preserved at: {sqlite_db_path}")
    print("💡 You can now update your .env file to use PostgreSQL and restart the application.")
    
    return True

def main():
    print("🚇 KMRL DocFlow - SQLite to PostgreSQL Migration")
    print("=" * 50)
    
    # Check if PostgreSQL URL is configured
    postgres_url = os.getenv("DATABASE_URL", "postgresql://postgres:ajaykumar@localhost:5432/kmrl_docs")
    print(f"🔗 PostgreSQL DATABASE_URL: {postgres_url}")
    if "postgresql://" not in postgres_url:
        print("❌ PostgreSQL DATABASE_URL not configured in .env file")
        print("Please update your .env file with a PostgreSQL DATABASE_URL first.")
        return
    
    print(f"📡 Target PostgreSQL: {postgres_url}")
    
    # Test PostgreSQL connection
    try:
        engine = create_engine(postgres_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✅ PostgreSQL connection successful")
    except Exception as e:
        print(f"❌ Cannot connect to PostgreSQL: {e}")
        print("Please ensure PostgreSQL is running and DATABASE_URL is correct.")
        return
    
    # Confirm migration
    response = input("\n🔄 Proceed with migration? (y/N): ").strip().lower()
    if response != 'y':
        print("Migration cancelled.")
        return
    
    # Run migration
    success = migrate_data()
    
    if success:
        print("\n✅ Migration completed!")
        print("Next steps:")
        print("1. Test the application with PostgreSQL")
        print("2. Verify all data is present")
        print("3. Update any backup scripts to use PostgreSQL")
        print("4. Consider removing the SQLite database file once satisfied")
    else:
        print("\n❌ Migration failed. Please check the error messages above.")

if __name__ == "__main__":
    main()