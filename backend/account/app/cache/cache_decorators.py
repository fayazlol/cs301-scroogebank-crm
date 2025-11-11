"""
Cache decorators for repository methods.

Simple decorators to cache GET operations and invalidate cache on write operations.
"""

from functools import wraps
from typing import Callable, List
import logging
from app.cache.redis_client import get_redis_client

logger = logging.getLogger(__name__)


def cache_result(key_prefix: str, ttl: int = 300):
    """
    Decorator to cache method results.
    
    Usage:
        @cache_result("accounts:by_id", ttl=600)
        def get_by_id(self, account_id: str):
            # ... database query ...
    
    Args:
        key_prefix: Prefix for the cache key (e.g., "accounts:by_id")
        ttl: Time-to-live in seconds (default: 5 minutes)
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Build cache key from function arguments
            # args[0] is 'self', args[1] is typically the ID
            cache_key_parts = [key_prefix]
            if len(args) > 1:
                cache_key_parts.append(str(args[1]))  # Add first argument (usually ID)
            cache_key = ":".join(cache_key_parts)
            
            # Try to get from cache
            redis_client = get_redis_client()
            cached_value = redis_client.get(cache_key)
            
            if cached_value is not None:
                logger.debug(f"Cache HIT: {cache_key}")
                # Convert dict back to the model type if needed
                return cached_value
            
            # Cache miss - call the actual function
            logger.debug(f"Cache MISS: {cache_key}")
            result = func(*args, **kwargs)
            
            # Cache the result if it's not None
            if result is not None:
                # Convert model to dict for caching
                if hasattr(result, 'model_dump'):
                    cache_data = result.model_dump()
                elif hasattr(result, 'dict'):
                    cache_data = result.dict()
                elif isinstance(result, list):
                    # Handle list of models
                    cache_data = [
                        item.model_dump() if hasattr(item, 'model_dump') else 
                        item.dict() if hasattr(item, 'dict') else item
                        for item in result
                    ]
                else:
                    cache_data = result
                
                redis_client.set(cache_key, cache_data, ttl=ttl)
            
            return result
        
        return wrapper
    return decorator


def invalidate_cache(*patterns: str):
    """
    Decorator to invalidate cache after write operations.
    
    Usage:
        @invalidate_cache("accounts:by_id:*", "accounts:agent:*")
        def create(self, account_data):
            # ... database insert ...
    
    Args:
        *patterns: Redis key patterns to delete (e.g., "accounts:*")
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Execute the function first
            result = func(*args, **kwargs)
            
            # Invalidate cache patterns
            redis_client = get_redis_client()
            for pattern in patterns:
                deleted_count = redis_client.delete_pattern(pattern)
                if deleted_count > 0:
                    logger.debug(f"Cache invalidated: {pattern} ({deleted_count} keys)")
            
            return result
        
        return wrapper
    return decorator
