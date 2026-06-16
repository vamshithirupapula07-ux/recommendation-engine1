"""
Candidate Generation Service
Uses Two-Tower embeddings and Qdrant for approximate nearest neighbor retrieval
"""

import logging
from typing import Dict, List, Any
import numpy as np
import asyncio

logger = logging.getLogger(__name__)


class CandidateGenerator:
    """
    Two-stage retrieval system:
    1. Two-Tower model: user tower + item tower -> embeddings
    2. Qdrant ANN: retrieve top-K similar items in <10ms
    """
    
    def __init__(self, embedding_dim: int = 128, top_k: int = 100):
        self.embedding_dim = embedding_dim
        self.top_k = top_k
        self.user_tower = None
        self.item_tower = None
        self.qdrant_client = None
        self.item_index = {}
        
        # Simulated item catalog
        self.item_catalog = self._generate_item_catalog(1000)
    
    async def initialize(self):
        """Initialize embeddings and vector store"""
        logger.info("Initializing Candidate Generator...")
        
        # Initialize Two-Tower models (simplified)
        self.user_tower = TwoTowerUserModel(self.embedding_dim)
        self.item_tower = TwoTowerItemModel(self.embedding_dim)
        
        # Pre-compute item embeddings
        await self._precompute_item_embeddings()
        
        logger.info("Candidate Generator initialized")
    
    async def _precompute_item_embeddings(self):
        """Pre-compute embeddings for all items"""
        logger.info(f"Pre-computing embeddings for {len(self.item_catalog)} items...")
        
        for item in self.item_catalog:
            embedding = self.item_tower.encode(item)
            self.item_index[item['item_id']] = embedding
    
    async def get_candidates(
        self,
        user_features: Dict[str, Any],
        user_context: Any,
        num_candidates: int = 100,
        filter_category: str = None,
        exclude_items: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate candidate items using Two-Tower model and ANN.
        
        Pipeline:
        1. Encode user -> user embedding
        2. Find nearest items in embedding space
        3. Apply filters (category, exclusions)
        4. Return top-K candidates
        """
        try:
            # Encode user
            user_embedding = self.user_tower.encode(user_features)
            
            # Find similar items using cosine similarity
            candidates = self._find_similar_items(
                user_embedding,
                num_candidates=num_candidates * 2,  # Over-retrieve for filtering
                exclude_items=exclude_items or []
            )
            
            # Apply category filter if specified
            if filter_category:
                candidates = [
                    c for c in candidates
                    if c['category'] == filter_category
                ]
            
            # Return top candidates
            return candidates[:num_candidates]
            
        except Exception as e:
            logger.error(f"Error generating candidates: {e}")
            return self._get_default_candidates(num_candidates)
    
    def _find_similar_items(
        self,
        user_embedding: np.ndarray,
        num_candidates: int,
        exclude_items: List[str]
    ) -> List[Dict[str, Any]]:
        """Find similar items using cosine similarity"""
        
        similarities = []
        
        for item in self.item_catalog:
            if item['item_id'] in exclude_items:
                continue
            
            item_embedding = self.item_index.get(item['item_id'])
            if item_embedding is None:
                continue
            
            # Cosine similarity
            similarity = np.dot(user_embedding, item_embedding) / (
                np.linalg.norm(user_embedding) * np.linalg.norm(item_embedding) + 1e-8
            )
            
            similarities.append({
                'item_id': item['item_id'],
                'item_name': item['item_name'],
                'category': item['category'],
                'similarity_score': float(similarity),
                'embedding': item_embedding.tolist()
            })
        
        # Sort by similarity and return top-K
        similarities.sort(key=lambda x: x['similarity_score'], reverse=True)
        return similarities[:num_candidates]
    
    def _get_default_candidates(self, num_candidates: int) -> List[Dict[str, Any]]:
        """Return default candidates (popular items)"""
        sorted_items = sorted(
            self.item_catalog,
            key=lambda x: x['popularity'],
            reverse=True
        )
        
        return [
            {
                'item_id': item['item_id'],
                'item_name': item['item_name'],
                'category': item['category'],
                'similarity_score': item['popularity'],
                'embedding': self.item_index[item['item_id']].tolist()
            }
            for item in sorted_items[:num_candidates]
        ]
    
    def _generate_item_catalog(self, num_items: int) -> List[Dict[str, Any]]:
        """Generate simulated item catalog"""
        categories = ['electronics', 'clothing', 'books', 'home', 'sports']
        
        catalog = []
        for i in range(num_items):
            catalog.append({
                'item_id': f'item_{i:06d}',
                'item_name': f'Product {i}',
                'category': categories[i % len(categories)],
                'popularity': np.random.uniform(0, 1),
                'price': np.random.uniform(10, 1000),
                'rating': np.random.uniform(2, 5)
            })
        
        return catalog
    
    async def close(self):
        """Cleanup resources"""
        logger.info("Closing Candidate Generator")


class TwoTowerUserModel:
    """User tower of Two-Tower model"""
    
    def __init__(self, embedding_dim: int):
        self.embedding_dim = embedding_dim
        # In production: PyTorch/TensorFlow model
        self.weights = np.random.randn(10, embedding_dim) * 0.01
    
    def encode(self, user_features: Dict[str, Any]) -> np.ndarray:
        """Encode user features to embedding"""
        
        # Extract numerical features
        features = np.array([
            user_features.get('interaction_count', 0) / 100,
            len(user_features.get('recent_clicks', [])) / 10,
            len(user_features.get('recent_purchases', [])) / 10,
            user_features.get('session_features', {}).get('click_through_rate', 0),
            user_features.get('session_features', {}).get('conversion_rate', 0),
            0.5,  # device encoding
            0.5,  # location encoding
            0.5,  # time encoding
            0.5,  # day encoding
            0.5   # hour encoding
        ])
        
        # Simple linear transformation (in production: deep neural network)
        embedding = np.dot(features, self.weights)
        
        # L2 normalization
        embedding = embedding / (np.linalg.norm(embedding) + 1e-8)
        
        return embedding


class TwoTowerItemModel:
    """Item tower of Two-Tower model"""
    
    def __init__(self, embedding_dim: int):
        self.embedding_dim = embedding_dim
        self.weights = np.random.randn(5, embedding_dim) * 0.01
    
    def encode(self, item: Dict[str, Any]) -> np.ndarray:
        """Encode item features to embedding"""
        
        # Extract features
        category_map = {
            'electronics': [1, 0, 0, 0, 0],
            'clothing': [0, 1, 0, 0, 0],
            'books': [0, 0, 1, 0, 0],
            'home': [0, 0, 0, 1, 0],
            'sports': [0, 0, 0, 0, 1]
        }
        
        features = np.array(
            category_map.get(item.get('category', 'electronics'), [0.2] * 5)
        )
        
        # Simple linear transformation
        embedding = np.dot(features, self.weights)
        
        # L2 normalization
        embedding = embedding / (np.linalg.norm(embedding) + 1e-8)
        
        return embedding
