"""
Cache Manager
Multi-layer caching: in-process LRU + Redis distributed cache
"""

import logging
import time
from typing import Any, Optional, Dict
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Tiered caching strategy:
    1. L1: In-process LRU cache (30s TTL) for hot user/item pairs
    2. L2: Redis cache (5min TTL) for pre-computed recommendations
    3. Pre-computed batch recommendations (1h TTL) for long-tail users
    """
    
    def __init__(
        self,
        l1_max_size: int = 10000,
        l1_ttl: int = 30,
        l2_ttl: int = 300
    ):
        self.l1_cache = OrderedDict()  # In-process LRU
        self.l1_max_size = l1_max_size
        self.l1_ttl = l1_ttl
        self.l1_timestamps = {}
        
        self.l2_ttl = l2_ttl
        self.redis_client = None
        
        self.hits = 0
        self.misses = 0
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Get value from cache (L1 -> L2)"""
        
        # Try L1 first
        value = self._get_l1(key)
        if value is not None:
            self.hits += 1
            return value
        
        # Try L2 (Redis)
        value = self._get_l2(key)
        if value is not None:
            self.hits += 1
            # Backfill to L1
            self._set_l1(key, value)
            return value
        
        self.misses += 1
        return None
    
    def set(self, key: str, value: Dict[str, Any], ttl: int = None):
        """Store value in cache (L1 + L2)"""
        
        if ttl is None:
            ttl = self.l2_ttl
        
        # Store in L1
        self._set_l1(key, value)
        
        # Store in L2 (Redis)
        self._set_l2(key, value, ttl)
    
    def delete(self, key: str):
        """Delete from all cache layers"""
        self._delete_l1(key)
        self._delete_l2(key)
    
    def clear(self):
        """Clear all caches"""
        self.l1_cache.clear()
        self.l1_timestamps.clear()
    
    def get_hit_rate(self) -> float:
        """Get cache hit rate"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'l1_size': len(self.l1_cache),
            'l1_max_size': self.l1_max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': self.get_hit_rate()
        }
    
    # L1 Cache Methods (In-Process LRU)
    
    def _get_l1(self, key: str) -> Optional[Dict[str, Any]]:
        """Get from L1 cache with expiration check"""
        
        if key not in self.l1_cache:
            return None
        
        # Check expiration
        timestamp = self.l1_timestamps.get(key)
        if timestamp and time.time() - timestamp > self.l1_ttl:
            # Expired
            self._delete_l1(key)
            return None
        
        # Move to end (LRU)
        self.l1_cache.move_to_end(key)
        
        return self.l1_cache[key]
    
    def _set_l1(self, key: str, value: Dict[str, Any]):
        """Set value in L1 cache with LRU eviction"""
        
        if key in self.l1_cache:
            self.l1_cache.move_to_end(key)
        else:
            if len(self.l1_cache) >= self.l1_max_size:
                # Evict oldest (first) item
                oldest_key = next(iter(self.l1_cache))
                self._delete_l1(oldest_key)
        
        self.l1_cache[key] = value
        self.l1_timestamps[key] = time.time()
    
    def _delete_l1(self, key: str):
        """Delete from L1 cache"""
        if key in self.l1_cache:
            del self.l1_cache[key]
        if key in self.l1_timestamps:
            del self.l1_timestamps[key]
    
    # L2 Cache Methods (Redis)
    
    def _get_l2(self, key: str) -> Optional[Dict[str, Any]]:
        """Get from L2 (Redis) cache"""
        
        if not self.redis_client:
            return None
        
        try:
            import json
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning(f"Error getting from L2 cache: {e}")
            return None
    
    def _set_l2(self, key: str, value: Dict[str, Any], ttl: int):
        """Set value in L2 (Redis) cache"""
        
        if not self.redis_client:
            return
        
        try:
            import json
            self.redis_client.setex(key, ttl, json.dumps(value))
        except Exception as e:
            logger.warning(f"Error setting L2 cache: {e}")
    
    def _delete_l2(self, key: str):
        """Delete from L2 (Redis) cache"""
        
        if not self.redis_client:
            return
        
        try:
            self.redis_client.delete(key)
        except Exception as e:
            logger.warning(f"Error deleting from L2 cache: {e}")


class ResponseCacheMiddleware:
    """ASGI middleware for caching HTTP responses"""
    
    def __init__(self, app):
        self.app = app
        self.cache = CacheManager()
    
    async def __call__(self, scope, receive, send):
        """Handle caching for GET requests"""
        
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Only cache GET requests
        if scope["method"] != "GET":
            await self.app(scope, receive, send)
            return
        
        # Get request path as cache key
        path = scope.get("path", "")
        cache_key = f"http:{path}"
        
        # Try to get from cache
        cached = self.cache.get(cache_key)
        if cached:
            # Return cached response
            await send({
                "type": "http.response.start",
                "status": 200,
                "headers": [[b"content-type", b"application/json"]],
            })
            await send({
                "type": "http.response.body",
                "body": __import__("json").dumps(cached).encode(),
            })

            return
        
        # Otherwise, process normally
        await self.app(scope, receive, send)
