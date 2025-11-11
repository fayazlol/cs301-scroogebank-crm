"""
Cache module for Redis integration
testing 11/11/2025

Provide caching functionality for the account

Usage:
    from app.cache import get_redis_client, cache_result, invalidate_cache
    
    # Get Redis client
    redis = get_redis_client()
    
    # Use decorators in repository
    @cache_result("accounts:by_id", ttl=300)
    def get_by_id(self, account_id):
        ...
    
    @invalidate_cache("accounts:*")
    def create(self, data):
        ...
"""

