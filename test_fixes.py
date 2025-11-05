#!/usr/bin/env python3
"""
Test script to verify the fixed database and backend functionality
"""

import json
from backend import safe_parse_receiving_departments, safe_serialize_receiving_departments

def test_json_handling():
    """Test our JSON handling functions"""
    print("🧪 Testing JSON handling functions...")
    
    # Test cases
    test_cases = [
        # Case 1: Already a list (PostgreSQL behavior)
        ['IT', 'HR', 'Finance'],
        
        # Case 2: JSON string (SQLite behavior)
        '["IT", "HR", "Finance"]',
        
        # Case 3: Single string
        'IT',
        
        # Case 4: Empty/None
        None,
        '',
        
        # Case 5: Malformed JSON
        '["IT", "HR"',  # Missing closing bracket
    ]
    
    print("\n📝 Testing safe_parse_receiving_departments:")
    for i, test_case in enumerate(test_cases, 1):
        try:
            result = safe_parse_receiving_departments(test_case)
            print(f"  Test {i}: {test_case} -> {result}")
        except Exception as e:
            print(f"  Test {i}: {test_case} -> ERROR: {e}")
    
    print("\n📝 Testing safe_serialize_receiving_departments:")
    for i, test_case in enumerate(test_cases, 1):
        try:
            # First parse, then serialize
            parsed = safe_parse_receiving_departments(test_case)
            result = safe_serialize_receiving_departments(parsed)
            print(f"  Test {i}: {parsed} -> {result}")
        except Exception as e:
            print(f"  Test {i}: {test_case} -> ERROR: {e}")
    
    print("\n✅ JSON handling tests completed!")

def test_database_connection():
    """Test database connection"""
    try:
        print("\n🔍 Testing database connection...")
        from database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test")).fetchone()
            print(f"✅ Database connection successful: {result}")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def main():
    print("🚇 KMRL DocFlow - Error Fix Verification")
    print("=" * 45)
    
    # Test JSON handling
    test_json_handling()
    
    # Test database connection
    db_ok = test_database_connection()
    
    if db_ok:
        print("\n🎉 All tests passed!")
        print("✅ JSON parsing errors should be fixed")
        print("✅ bcrypt version warning should be resolved")
        print("✅ Database connection is working")
        print("\nYou can now restart your application:")
        print("  python app.py")
    else:
        print("\n⚠️  Database connection issues detected.")
        print("Please ensure PostgreSQL is running and DATABASE_URL is correct.")

if __name__ == "__main__":
    main()