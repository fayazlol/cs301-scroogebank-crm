"""
Root conftest.py for all backend tests.
Configures Python path and AWS mocking for all test modules.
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

# Set up mock AWS credentials to prevent boto3 from requiring real credentials
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
os.environ.setdefault("AWS_SESSION_TOKEN", "testing")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

# Set other required environment variables for testing
os.environ.setdefault("FLASK_SECRET_KEY", "test-secret-key-for-testing")
os.environ.setdefault("COGNITO_USER_POOL_ID", "us-east-1_TESTPOOL")
os.environ.setdefault("LOG_LEVEL", "INFO")

# DynamoDB table names for log service
os.environ.setdefault("USER_ACTIVITY_TABLE", "test-user-activity")
os.environ.setdefault("TRANSACTION_LOG_TABLE", "test-transaction-log")
os.environ.setdefault("APPLICATION_LOG_TABLE", "test-application-log")

# Database configuration for client/account services (prevents actual DB connection)
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "test_db")
os.environ.setdefault("DB_USER", "test_user")
os.environ.setdefault("DB_PASSWORD", "test_password")
os.environ.setdefault("USE_IAM_AUTH", "false")

# Transaction service environment variables
os.environ.setdefault("DB_PASSWORD_SECRET_ARN", "arn:aws:secretsmanager:us-east-1:123456789012:secret:test-db-password")
