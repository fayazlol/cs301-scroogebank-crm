"""
Redis cache manager for Client Service.
Provides caching layer to reduce database load and improve response times.
"""
import json
import logging
from typing import Optional, Any, List
from functools import lru_cache
import redis
from app.config.settings import get_settings

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Redis cache manager with connection pooling and error handling.
    Gracefully degrades if Redis is unavailable.
    """
    
    _instance: Optional['CacheManager'] = None
    _client: Optional[redis.Redis] = None
    
    def __init__(self):
        """Initialize cache manager - singleton pattern"""
        if CacheManager._instance is not None:
            raise RuntimeError("CacheManager is a singleton. Use get_cache_manager() instead.")
        
        self.settings = get_settings()
        self._enabled = False
        self._client = None
        
        # Try to connect to Redis if configured
        if self.settings.REDIS_HOST and self.settings.REDIS_PORT:
            try:
                self._client = redis.Redis(
                    host=self.settings.REDIS_HOST,
                    port=self.settings.REDIS_PORT,
                    db=0,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_timeout=5,
                    retry_on_timeout=True,
                    health_check_interval=30
                )
                # Test connection
                self._client.ping()
                self._enabled = True
                logger.info(f"Redis cache connected successfully to {self.settings.REDIS_HOST}:{self.settings.REDIS_PORT}")
            except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
                logger.warning(f"Redis cache unavailable: {e}. Continuing without cache.")
                self._client = None
                self._enabled = False
        else:
            logger.info("Redis not configured (REDIS_HOST/REDIS_PORT not set). Continuing without cache.")
    
    @property
    def enabled(self) -> bool:
        """Check if cache is enabled and connected"""
        return self._enabled and self._client is not None
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value if found, None otherwise
        """
        if not self.enabled:
            return None
        
        try:
            value = self._client.get(key)
            if value is None:
                return None
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                # If not JSON, return as string
                return value
        except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
            logger.warning(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """
        Set value in cache with TTL.
        
        Args:
            key: Cache key
            value: Value to cache (will be JSON serialized)
            ttl: Time to live in seconds (default: 1 hour)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            # Serialize value to JSON
            if isinstance(value, (dict, list)):
                serialized = json.dumps(value, default=str)
            elif isinstance(value, str):
                serialized = value
            else:
                serialized = json.dumps(value, default=str)
            
            return self._client.setex(key, ttl, serialized)
        except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
            logger.warning(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            return bool(self._client.delete(key))
        except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
            logger.warning(f"Cache delete error for key {key}: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.
        
        Args:
            pattern: Redis key pattern (e.g., "client:*")
            
        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0
        
        try:
            keys = self._client.keys(pattern)
            if keys:
                return self._client.delete(*keys)
            return 0
        except (redis.ConnectionError, redis.TimeoutError, Exception) as e:
            logger.warning(f"Cache delete_pattern error for pattern {pattern}: {e}")
            return 0
    
    def clear_client_cache(self, client_id: str) -> int:
        """
        Clear all cache entries for a specific client.
        
        Args:
            client_id: Client ID
            
        Returns:
            Number of keys deleted
        """
        patterns = [
            f"client:id:{client_id}",
            f"client:email:*",  # Will need to invalidate by email lookup
            f"client:phone:*",   # Will need to invalidate by phone lookup
            f"client:agent:{client_id}:*",  # Agent's client list
        ]
        
        deleted = 0
        for pattern in patterns:
            deleted += self.delete_pattern(pattern)
        
        return deleted
    
    def clear_agent_cache(self, agent_id: str) -> int:
        """
        Clear all cache entries for an agent's clients.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Number of keys deleted
        """
        return self.delete_pattern(f"client:agent:{agent_id}:*")
    
    def health_check(self) -> bool:
        """
        Check if Redis connection is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            return self._client.ping()
        except Exception:
            return False


def get_cache_manager() -> CacheManager:
    """
    Get singleton CacheManager instance.
    Uses eager initialization - should be called at app startup.
    
    Returns:
        CacheManager instance
    """
    if CacheManager._instance is None:
        CacheManager._instance = CacheManager()
    return CacheManager._instance


def initialize_cache() -> CacheManager:
    """
    Eagerly initialize the cache manager at application startup.
    This ensures Redis connection is established early and any
    configuration issues are detected immediately.
    
    Returns:
        CacheManager instance
    """
    return get_cache_manager()

