#!/usr/bin/env python3
"""
Test script for Aurora RDS connectivity with different authentication methods.
Run this locally or in a container with AWS credentials configured.
"""
import os
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

def test_iam_token_generation(): 
    """Test IAM token generation"""
    print("\n=== Testing IAM Token Generation ===")
    from app.database.aurora_auth import get_aurora_auth_manager
    
    region = os.getenv('AWS_REGION', 'ap-southeast-1')
    db_host = os.getenv('DB_HOST')
    db_port = int(os.getenv('DB_PORT', 3306))
    db_user = os.getenv('DB_USER')
    
    if not all([db_host, db_user]):
        print("❌ Missing required env vars: DB_HOST, DB_USER")
        return False
    
    try:
        auth_mgr = get_aurora_auth_manager(region)
        token = auth_mgr.generate_iam_auth_token(
            db_hostname=db_host,
            port=db_port,
            db_username=db_user
        )
        print(f"✅ IAM token generated successfully")
        print(f"   Token preview: {token[:60]}...")
        print(f"   Token length: {len(token)} characters")
        return True
    except Exception as e:
        print(f"❌ Failed to generate IAM token: {e}")
        return False


def test_secrets_manager():
    """Test Secrets Manager retrieval"""
    print("\n=== Testing Secrets Manager ===")
    from app.database.aurora_auth import get_aurora_auth_manager
    
    secret_arn = os.getenv('DB_SECRET_ARN')
    if not secret_arn:
        print("⚠️  DB_SECRET_ARN not set, skipping test")
        return None
    
    region = os.getenv('AWS_REGION', 'ap-southeast-1')
    
    try:
        auth_mgr = get_aurora_auth_manager(region)
        credentials = auth_mgr.get_secret(secret_arn)
        print(f"✅ Secret retrieved successfully")
        print(f"   Username: {credentials.get('username')}")
        print(f"   Host: {credentials.get('host')}")
        print(f"   Database: {credentials.get('dbname')}")
        print(f"   Password: {'*' * len(credentials.get('password', ''))}")
        return True
    except Exception as e:
        print(f"❌ Failed to retrieve secret: {e}")
        return False


def test_database_connection():
    """Test database connection"""
    print("\n=== Testing Database Connection ===")
    
    try:
        from app.database.connection import db_connection
        from app.config.settings import get_settings
        
        settings = get_settings()
        print(f"DB Host: {settings.DB_HOST}")
        print(f"DB Port: {settings.DB_PORT}")
        print(f"DB Name: {settings.DB_NAME}")
        print(f"DB User: {settings.DB_USER}")
        print(f"Use IAM Auth: {settings.USE_IAM_AUTH}")
        print(f"Secret ARN: {settings.DB_SECRET_ARN or 'Not set'}")
        
        # Initialize connection
        db_connection.initialize()
        print("✅ Database engine initialized")
        
        # Test query
        with db_connection.get_session() as session:
            result = session.execute("SELECT 1 as test")
            row = result.fetchone()
            print(f"✅ Database connection successful! Query result: {row[0]}")
            
            # Test database info
            result = session.execute("SELECT DATABASE(), VERSION()")
            db_info = result.fetchone()
            print(f"   Connected to database: {db_info[0]}")
            print(f"   MySQL version: {db_info[1]}")
            
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_health_endpoint():
    """Test application health endpoint"""
    print("\n=== Testing Application Health ===")
    try:
        from app.main import app
        
        with app.test_client() as client:
            response = client.get('/health')
            print(f"✅ Health endpoint returned {response.status_code}")
            print(f"   Response: {response.get_json()}")
            return response.status_code == 200
    except Exception as e:
        print(f"❌ Health endpoint test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Aurora RDS Connection Test Suite")
    print("=" * 60)
    
    # Check environment
    print("\n=== Environment Configuration ===")
    print(f"DB_HOST: {os.getenv('DB_HOST', 'Not set')}")
    print(f"DB_USER: {os.getenv('DB_USER', 'Not set')}")
    print(f"USE_IAM_AUTH: {os.getenv('USE_IAM_AUTH', 'False')}")
    print(f"DB_SECRET_ARN: {os.getenv('DB_SECRET_ARN', 'Not set')}")
    print(f"AWS_REGION: {os.getenv('AWS_REGION', 'Not set')}")
    
    results = {}
    
    # Test IAM token generation if enabled
    if os.getenv('USE_IAM_AUTH', 'False').lower() == 'true':
        results['IAM Token'] = test_iam_token_generation()
    
    # Test Secrets Manager if configured
    if os.getenv('DB_SECRET_ARN'):
        results['Secrets Manager'] = test_secrets_manager()
    
    # Test database connection
    results['Database Connection'] = test_database_connection()
    
    # Test health endpoint
    results['Health Endpoint'] = test_health_endpoint()
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    for test_name, result in results.items():
        if result is True:
            print(f"✅ {test_name}: PASSED")
        elif result is False:
            print(f"❌ {test_name}: FAILED")
        else:
            print(f"⚠️  {test_name}: SKIPPED")
    
    # Exit code
    failed = [name for name, result in results.items() if result is False]
    if failed:
        print(f"\n❌ {len(failed)} test(s) failed: {', '.join(failed)}")
        sys.exit(1)
    else:
        print("\n✅ All tests passed!")
        sys.exit(0)


if __name__ == '__main__':
    main()
