# app/database/aurora_auth.py
"""
AWS Aurora RDS authentication helpers using boto3.
Supports IAM authentication and Secrets Manager integration.
"""
import boto3
import json
import logging
from typing import Optional, Dict
from functools import lru_cache

logger = logging.getLogger(__name__)


class AuroraAuthManager:
    """Manages Aurora RDS authentication via IAM or Secrets Manager"""
    
    def __init__(self, region: str):
        self.region = region
        self._rds_client = None
        self._secrets_client = None
    
    @property
    def rds_client(self):
        """Lazy-load RDS client"""
        if self._rds_client is None:
            self._rds_client = boto3.client('rds', region_name=self.region)
        return self._rds_client
    
    @property
    def secrets_client(self):
        """Lazy-load Secrets Manager client"""
        if self._secrets_client is None:
            self._secrets_client = boto3.client('secretsmanager', region_name=self.region)
        return self._secrets_client
    
    def generate_iam_auth_token(
        self,
        db_hostname: str,
        port: int,
        db_username: str
    ) -> str:
        """
        Generate IAM authentication token for Aurora RDS.
        
        The token is valid for 15 minutes and can be used as the password
        when connecting to RDS with IAM authentication enabled.
        
        Prerequisites:
        - RDS instance must have IAM database authentication enabled
        - IAM role/user must have rds-db:connect permission
        - Database user must be created with AWSAuthenticationPlugin
        
        Example SQL to create IAM user in Aurora:
        CREATE USER 'iam_user' IDENTIFIED WITH AWSAuthenticationPlugin AS 'RDS';
        GRANT ALL PRIVILEGES ON banking.* TO 'iam_user'@'%';
        """
        try:
            token = self.rds_client.generate_db_auth_token(
                DBHostname=db_hostname,
                Port=port,
                DBUsername=db_username,
                Region=self.region
            )
            logger.debug(f"Generated IAM auth token for user {db_username}")
            return token
        except Exception as e:
            logger.error(f"Failed to generate IAM auth token: {e}")
            raise
    
    def get_secret(self, secret_arn: str) -> Dict[str, str]:
        """
        Retrieve database credentials from AWS Secrets Manager.
        
        Expected secret format (JSON):
        {
          "username": "admin",
          "password": "your-password",
          "engine": "mysql",
          "host": "your-cluster.region.rds.amazonaws.com",
          "port": 3306,
          "dbname": "banking"
        }
        """
        try:
            response = self.secrets_client.get_secret_value(SecretId=secret_arn)
            secret_string = response['SecretString']
            credentials = json.loads(secret_string)
            logger.debug(f"Retrieved credentials from Secrets Manager: {secret_arn}")
            return credentials
        except Exception as e:
            logger.error(f"Failed to retrieve secret {secret_arn}: {e}")
            raise
    
    @lru_cache(maxsize=1)
    def get_cached_secret(self, secret_arn: str) -> Dict[str, str]:
        """
        Cached version of get_secret to reduce API calls.
        Cache is cleared on app restart.
        """
        return self.get_secret(secret_arn)


def get_aurora_auth_manager(region: str) -> AuroraAuthManager:
    """Get singleton Aurora auth manager"""
    return AuroraAuthManager(region)
