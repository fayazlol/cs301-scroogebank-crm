"""Cache module for Client Service"""
from app.cache.redis_cache import get_cache_manager, initialize_cache

__all__ = ['get_cache_manager', 'initialize_cache']

