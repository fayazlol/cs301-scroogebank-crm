"""Configuration and routing for audit log processing."""
import os
from typing import Dict, Set

# DynamoDB table names from environment variables
USER_ACTIVITY_TABLE = os.getenv("USER_ACTIVITY_TABLE")
TRANSACTION_LOGS_TABLE = os.getenv("TRANSACTION_LOGS_TABLE")
APPLICATION_LOGS_TABLE = os.getenv("APPLICATION_LOGS_TABLE") 

# Event type routing configuration
USER_ACTIVITY_EVENTS: Set[str] = {
    'client_profile_action',
    'account_action',
    'user_management_action'
}

TRANSACTION_LOG_EVENTS: Set[str] = {
    'file_processing_completed',
    'file_content_retrieved',
    'file_processing_failure'
}

APPLICATION_LOG_EVENTS: Set[str] = {
    'lambda_started',
    'lambda_completed'
}

# Table to partition key mapping
TABLE_PARTITION_KEYS: Dict[str, str] = {
    USER_ACTIVITY_TABLE: 'activity_id',
    TRANSACTION_LOGS_TABLE: 'log_id',
    APPLICATION_LOGS_TABLE: 'log_id',
}
