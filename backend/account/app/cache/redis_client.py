"""
Redis Cache Client for Account Service

Simple Redis client wrapper for caching account data.
Handles connection management and provides basic get/set/delete operations.
"""

import redis
import json
import logging
from typing import Optional, Any
from datetime import date, datetime
from decimal import Decimal
from app.config.settings import get_settings

logger = logging.getLogger(__name__)


def _json_serializer(obj):
    """Custom JSON serializer for objects not serializable by default json module"""
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return str(obj)
    raise TypeError(f"Type {type(obj)} not serializable")


class RedisClient:
    """
    Redis client wrapper for caching operations.
    
    Features:
    - Connection pooling
    - Automatic JSON serialization/deserialization
    - Graceful degradation (returns None on errors, doesn't crash)
    - TTL support
    """
    
    def __init__(self):
        """Initialize Redis connection pool"""
        settings = get_settings()
        self._client = None
        
        # Only initialize if Redis host is configured
        if settings.REDIS_HOST:
            try:
                self._client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    decode_responses=True,  # Automatically decode bytes to strings
                    socket_connect_timeout=2,  # 2 second connection timeout
                    socket_timeout=2,  # 2 second read/write timeout
                    retry_on_timeout=True,
                    health_check_interval=30  # Check connection health every 30s
                )
                # Test connection
                self._client.ping()
                msg = f"✓ Redis connected: {settings.REDIS_HOST}:{settings.REDIS_PORT}"
                logger.info(msg)
                print(msg)  # Ensure it appears in CloudWatch
            except Exception as e:
                msg = f"Redis connection failed: {e}. Caching disabled."
                logger.warning(msg)
                print(msg)  # Ensure it appears in CloudWatch
                self._client = None
        else:
            msg = "Redis not configured. Caching disabled."
            logger.info(msg)
            print(msg)  # Ensure it appears in CloudWatch
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value (deserialized from JSON) or None if not found/error
        """
        if not self._client:
            return None
        
        try:
            value = self._client.get(key)
            if value:
                print(f"[REDIS] Cache HIT: {key}")
                return json.loads(value)
            print(f"[REDIS] Cache MISS: {key}")
            return None
        except Exception as e:
            msg = f"Redis GET error for key '{key}': {e}"
            logger.warning(msg)
            print(f"[REDIS ERROR] {msg}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """
        Set value in cache with TTL.
        
        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time-to-live in seconds (default: 5 minutes)
            
        Returns:
            True if successful, False otherwise
        """
        if not self._client:
            return False
        
        try:
            serialized = json.dumps(value, default=_json_serializer)
            self._client.setex(key, ttl, serialized)
            print(f"[REDIS] Cache SET: {key} (TTL: {ttl}s)")
            return True
        except Exception as e:
            msg = f"Redis SET error for key '{key}': {e}"
            logger.warning(msg)
            print(f"[REDIS ERROR] {msg}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self._client:
            return False
        
        try:
            self._client.delete(key)
            print(f"[REDIS] Cache DELETE: {key}")
            return True
        except Exception as e:
            msg = f"Redis DELETE error for key '{key}': {e}"
            logger.warning(msg)
            print(f"[REDIS ERROR] {msg}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.
        
        Args:
            pattern: Redis key pattern (e.g., "accounts:agent:*")
            
        Returns:
            Number of keys deleted
        """
        if not self._client:
            return 0
        
        try:
            keys = self._client.keys(pattern)
            if keys:
                deleted = self._client.delete(*keys)
                print(f"[REDIS] Cache INVALIDATED: {pattern} ({deleted} keys deleted)")
                return deleted
            return 0
        except Exception as e:
            msg = f"Redis DELETE_PATTERN error for pattern '{pattern}': {e}"
            logger.warning(msg)
            print(f"[REDIS ERROR] {msg}")
            return 0
    
    def is_connected(self) -> bool:
        """Check if Redis is connected and healthy"""
        if not self._client:
            return False
        
        try:
            self._client.ping()
            return True
        except:
            return False


# Global Redis client instance
_redis_client = None


def get_redis_client() -> RedisClient:
    """
    Get global Redis client instance (singleton pattern).
    
    Returns:
        RedisClient instance
    """
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client
