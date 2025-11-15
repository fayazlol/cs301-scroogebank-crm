"""
Root conftest.py for all backend tests.
Configures Python path and AWS credentials (mock or real) for all test modules.
"""
import sys
import os
from pathlib import Path

# Add project root to Python path FIRST (highest priority)
# This allows imports like "from backend.user.model import User" to work
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# NOTE: All backend services now use relative imports (e.g., "from .models import Transaction")
# so we do NOT add service directories to sys.path.
# Tests import using absolute paths: "from backend.transaction import Transaction"
# 
# For ECS services (client, account), tests define models/enums locally to avoid
# triggering app initialization and database connections.

# ==============================================================================
# AWS CREDENTIALS CONFIGURATION
# ==============================================================================
# Load .env file if it exists (for local integration testing with real AWS)
# If .env is missing, fall back to mock credentials for unit tests
try:
    from dotenv import load_dotenv
    env_file = project_root / '.env'
    if env_file.exists():
        load_dotenv(env_file)
        if os.getenv('USE_REAL_AWS', 'false').lower() == 'true':
            print("✅ Using REAL AWS credentials from .env file")
            print(f"   Region: {os.getenv('AWS_REGION', 'not set')}")
            print(f"   Cognito Pool: {os.getenv('COGNITO_USER_POOL_ID', 'not set')}")
        else:
            print("ℹ️  .env file exists but USE_REAL_AWS=false, using mock credentials")
            # Override with mock credentials
            os.environ["AWS_ACCESS_KEY_ID"] = "testing"
            os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
            os.environ["AWS_SECURITY_TOKEN"] = "testing"
            os.environ["AWS_SESSION_TOKEN"] = "testing"
            os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    else:
        raise FileNotFoundError("No .env file")
except (ImportError, FileNotFoundError):
    # python-dotenv not installed or .env doesn't exist - use mock credentials
    print("ℹ️  Using MOCK AWS credentials for unit tests")
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
    os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
    os.environ.setdefault("AWS_SESSION_TOKEN", "testing")
    os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

# Set other required environment variables for testing
os.environ.setdefault("FLASK_SECRET_KEY", os.getenv("FLASK_SECRET_KEY", "test-secret-key-for-testing"))
os.environ.setdefault("COGNITO_USER_POOL_ID", os.getenv("COGNITO_USER_POOL_ID", "us-east-1_TESTPOOL"))
os.environ.setdefault("LOG_LEVEL", os.getenv("LOG_LEVEL", "INFO"))
os.environ.setdefault("ROOT_ADMIN_ID", os.getenv("ROOT_ADMIN_ID", "test-root-admin-id-12345"))

# DynamoDB table names for log service
os.environ.setdefault("USER_ACTIVITY_TABLE", os.getenv("USER_ACTIVITY_TABLE", "test-user-activity"))
os.environ.setdefault("TRANSACTION_LOG_TABLE", os.getenv("TRANSACTION_LOGS_TABLE", "test-transaction-log"))
os.environ.setdefault("APPLICATION_LOG_TABLE", os.getenv("APPLICATION_LOGS_TABLE", "test-application-log"))

# Database configuration for client/account services (prevents actual DB connection)
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "test_db")
os.environ.setdefault("DB_USER", "test_user")
os.environ.setdefault("DB_PASSWORD", "test_password")
os.environ.setdefault("USE_IAM_AUTH", "false")

# Transaction service environment variables
os.environ.setdefault("DB_PASSWORD_SECRET_ARN", os.getenv("DB_PASSWORD_SECRET_ARN", "arn:aws:secretsmanager:us-east-1:123456789012:secret:test-db-password"))
