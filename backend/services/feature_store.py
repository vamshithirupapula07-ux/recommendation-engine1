"""
Feature Store Service
Manages online features (Redis) and offline features (Parquet/DuckDB)
"""

import logging
from typing import Dict, List, Optional, Any
import asyncio
from datetime import datetime, timedelta
import numpy as np
import redis
import json

logger = logging.getLogger(__name__)


class FeatureStore:
    """
    Dual-layer feature store:
    - Online layer: Redis for <10ms feature retrieval
    - Offline layer: Parquet/DuckDB for batch training
    """
    
    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379):
        self.redis_client = None
        self.redis_host = redis_host
        self.redis_port = redis_port
        
        # Feature definitions
        self.user_feature_keys = [
            'recent_clicks',
            'recent_purchases',
            'interaction_count',
            'session_features',
            'device_type',
            'location',
            'user_embeddings'
        ]
        
        self.item_feature_keys = [
            'item_embeddings',
            'popularity_score',
            'trending_score',
            'category',
            'attributes',
            'provider_id'
        ]
    
    async def initialize(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                decode_responses=True,
                socket_connect_timeout=5
            )
            self.redis_client.ping()
            logger.info("Feature Store initialized successfully")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}. Using in-memory store.")
            self.redis_client = None
            self.use_in_memory = True
            self.in_memory_store = {}
    
    async def get_user_features(
        self,
        user_id: str,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Retrieve user features from online store (Redis).
        If not found, compute from offline store.
        """
        try:
            # Try Redis
            cache_key = f"user_features:{user_id}"
            cached = self._get_from_store(cache_key)
            
            if cached:
                features = json.loads(cached)
                features['cached'] = True
                return features
            
            # Compute features if not cached
            features = self._compute_user_features(user_id, session_id)
            
            # Store in Redis with TTL
            self._set_in_store(
                cache_key,
                json.dumps(features),
                ttl=3600  # 1 hour
            )
            
            return features
            
        except Exception as e:
            logger.error(f"Error getting user features for {user_id}: {e}")
            return self._get_default_user_features(user_id)
    
    async def get_item_features(self, item_id: str) -> Dict[str, Any]:
        """Retrieve item features from online store"""
        try:
            cache_key = f"item_features:{item_id}"
            cached = self._get_from_store(cache_key)
            
            if cached:
                return json.loads(cached)
            
            # Compute if not cached
            features = self._compute_item_features(item_id)
            self._set_in_store(cache_key, json.dumps(features), ttl=3600)
            
            return features
            
        except Exception as e:
            logger.error(f"Error getting item features for {item_id}: {e}")
            return self._get_default_item_features(item_id)
    
    async def get_batch_features(
        self,
        user_ids: List[str],
        item_ids: List[str]
    ) -> tuple:
        """Retrieve multiple features efficiently"""
        user_features = [
            await self.get_user_features(uid, "batch") for uid in user_ids
        ]
        item_features = [
            await self.get_item_features(iid) for iid in item_ids
        ]
        return user_features, item_features
    
    async def publish_interaction_event(self, event):
        """Publish interaction event to Kafka for streaming"""
        # In production, this would be sent to Kafka
        logger.info(f"Publishing interaction event: {event.user_id} -> {event.item_id}")
        try:
            # Simulate Kafka publish
            await asyncio.sleep(0.01)
        except Exception as e:
            logger.error(f"Error publishing event: {e}")
    
    async def update_user_features(self, user_id: str, interaction_event):
        """Update user features based on interaction event"""
        try:
            # Get current features
            current = await self.get_user_features(user_id, interaction_event.session_id)
            
            # Update based on interaction type
            if interaction_event.interaction_type == "click":
                current['recent_clicks'].append({
                    'item_id': interaction_event.item_id,
                    'timestamp': interaction_event.timestamp
                })
            elif interaction_event.interaction_type == "purchase":
                current['recent_purchases'].append({
                    'item_id': interaction_event.item_id,
                    'value': interaction_event.value,
                    'timestamp': interaction_event.timestamp
                })
            
            current['interaction_count'] = current.get('interaction_count', 0) + 1
            current['last_update'] = datetime.now().isoformat()
            
            # Store updated features
            cache_key = f"user_features:{user_id}"
            self._set_in_store(cache_key, json.dumps(current), ttl=3600)
            
        except Exception as e:
            logger.error(f"Error updating user features: {e}")
    
    def _compute_user_features(self, user_id: str, session_id: str) -> Dict[str, Any]:
        """Compute user features from interaction history"""
        return {
            'user_id': user_id,
            'session_id': session_id,
            'recent_clicks': [],
            'recent_purchases': [],
            'interaction_count': 0,
            'session_features': {
                'session_duration': 0.0,
                'click_through_rate': 0.0,
                'conversion_rate': 0.0
            },
            'device_type': 'web',
            'location': 'unknown',
            'user_embeddings': np.random.randn(128).tolist(),  # Placeholder
            'cached': False,
            'created_at': datetime.now().isoformat()
        }
    
    def _compute_item_features(self, item_id: str) -> Dict[str, Any]:
        """Compute item features"""
        return {
            'item_id': item_id,
            'item_embeddings': np.random.randn(128).tolist(),  # Placeholder
            'popularity_score': np.random.uniform(0, 1),
            'trending_score': np.random.uniform(0, 1),
            'category': 'electronics',
            'attributes': {
                'brand': 'example_brand',
                'price': np.random.uniform(10, 1000),
                'rating': np.random.uniform(3, 5)
            },
            'provider_id': 'provider_001',
            'created_at': datetime.now().isoformat()
        }
    
    def _get_default_user_features(self, user_id: str) -> Dict[str, Any]:
        """Get default features for new users"""
        return {
            'user_id': user_id,
            'recent_clicks': [],
            'recent_purchases': [],
            'interaction_count': 0,
            'is_new_user': True,
            'user_embeddings': np.random.randn(128).tolist()
        }
    
    def _get_default_item_features(self, item_id: str) -> Dict[str, Any]:
        """Get default features for new items"""
        return {
            'item_id': item_id,
            'item_embeddings': np.random.randn(128).tolist(),
            'popularity_score': 0.5,
            'is_new_item': True,
            'category': 'unknown'
        }
    
    def _get_from_store(self, key: str) -> Optional[str]:
        """Get value from store"""
        try:
            if hasattr(self, 'redis_client') and self.redis_client:
                return self.redis_client.get(key)
            else:
                return self.in_memory_store.get(key)
        except Exception as e:
            logger.warning(f"Error retrieving from store: {e}")
            return None
    
    def _set_in_store(self, key: str, value: str, ttl: int = 3600):
        """Set value in store with TTL"""
        try:
            if hasattr(self, 'redis_client') and self.redis_client:
                self.redis_client.setex(key, ttl, value)
            else:
                self.in_memory_store[key] = value
        except Exception as e:
            logger.warning(f"Error storing in store: {e}")
    
    async def close(self):
        """Close connections"""
        if self.redis_client:
            try:
                self.redis_client.close()
            except Exception as e:
                logger.error(f"Error closing Redis: {e}")
