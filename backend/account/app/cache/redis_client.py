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
    def __init__(self):
        settings = get_settings()
        self._client = None
        
        if settings.REDIS_HOST:
            try:
                self._client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    decode_responses=True, 
                    socket_connect_timeout=2, 
                    socket_timeout=2,  # 2 second read/write timeout
                    retry_on_timeout=True,
                    health_check_interval=30  
                )
                # Test connection
                self._client.ping()
                msg = f"Redis connected: {settings.REDIS_HOST}:{settings.REDIS_PORT}"
                logger.info(msg)
                print(msg)  
            except Exception as e:
                msg = f"Redis connection failed: {e}"
                logger.warning(msg)
                print(msg)  
                self._client = None
        else:
            msg = "Redis not configured"
            logger.info(msg)
            print(msg) 

#get cached values   
    def get(self, key: str) -> Optional[Any]:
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
        
 #set values in cache      
    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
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
        
#delete values in cache   
    def delete(self, key: str) -> bool:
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

#delete based on patter matching (e.g., "accounts:agent:*"), returns number of keys   
    def delete_pattern(self, pattern: str) -> int:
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
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client
