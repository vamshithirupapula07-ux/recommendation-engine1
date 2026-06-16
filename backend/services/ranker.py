"""
DLRM (Deep Learning Recommendation Model) Re-Ranker
Scores candidate items using dense and sparse features
"""

import logging
from typing import Dict, List, Any
import numpy as np
try:
    from scipy.special import expit  # sigmoid
except ImportError:
    # Sigmoid function fallback when scipy is not available (e.g. on Python 3.14 without compilers)
    def expit(x):
        return 1 / (1 + np.exp(-x))

logger = logging.getLogger(__name__)


class DLRMRanker:
    """
    Deep Learning Recommendation Model (DLRM)
    
    Architecture:
    - Bottom MLP: processes dense features
    - Embedding tables: processes sparse features
    - Interaction layer: computes feature crosses
    - Top MLP: final scoring
    """
    
    def __init__(self, dense_dim: int = 13, sparse_features: int = 26):
        self.dense_dim = dense_dim
        self.sparse_features = sparse_features
        self.is_initialized = False
    
    async def initialize(self):
        """Initialize DLRM model (simplified)"""
        logger.info("Initializing DLRM Ranker...")
        
        # In production: Load pre-trained PyTorch model
        self.bottom_mlp = SimpleMLP(input_dim=13, hidden_dims=[64, 32])
        self.top_mlp = SimpleMLP(input_dim=35, hidden_dims=[64, 32, 1])
        
        self.is_initialized = True
        logger.info("DLRM Ranker initialized")
    
    async def score_candidates(
        self,
        candidates: List[Dict[str, Any]],
        user_features: Dict[str, Any],
        user_context: Any
    ) -> List[Dict[str, Any]]:
        """
        Score candidates using DLRM.
        
        Returns candidates sorted by predicted CTR.
        """
        
        if not self.is_initialized:
            await self.initialize()
        
        scored_candidates = []
        
        for candidate in candidates:
            # Extract features
            dense_features = self._extract_dense_features(
                user_features=user_features,
                item_features=candidate,
                user_context=user_context
            )
            
            sparse_features = self._extract_sparse_features(
                user_features=user_features,
                item_features=candidate
            )
            
            # Forward pass
            score = self._forward(dense_features, sparse_features)
            
            candidate_scored = candidate.copy()
            candidate_scored['dlrm_score'] = float(score)
            candidate_scored['score'] = float(score)  # Primary ranking score
            candidate_scored['explanation'] = [
                f"CTR prediction: {score:.3f}",
                f"Category match: {user_features.get('preferred_category', 'unknown')}",
                f"User-item similarity: {candidate.get('similarity_score', 0):.3f}"
            ]
            
            scored_candidates.append(candidate_scored)
        
        # Sort by score descending
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        
        return scored_candidates
    
    def _extract_dense_features(
        self,
        user_features: Dict[str, Any],
        item_features: Dict[str, Any],
        user_context: Any
    ) -> np.ndarray:
        """Extract dense features for DLRM"""
        
        # 13 dense features
        features = np.array([
            user_features.get('interaction_count', 0) / 1000,  # normalized
            len(user_features.get('recent_clicks', [])) / 100,
            len(user_features.get('recent_purchases', [])) / 100,
            user_features.get('session_features', {}).get('click_through_rate', 0),
            user_features.get('session_features', {}).get('conversion_rate', 0),
            item_features.get('similarity_score', 0),
            item_features.get('popularity_score', 0) if isinstance(item_features, dict) else 0.5,
            item_features.get('trending_score', 0) if isinstance(item_features, dict) else 0.5,
            np.random.uniform(0, 1),  # temporal feature
            np.random.uniform(0, 1),  # contextual feature
            np.random.uniform(0, 1),  # device feature
            np.random.uniform(0, 1),  # location feature
            np.random.uniform(0, 1)   # time-of-day feature
        ])
        
        return np.clip(features, 0, 1)
    
    def _extract_sparse_features(
        self,
        user_features: Dict[str, Any],
        item_features: Dict[str, Any]
    ) -> Dict[str, int]:
        """Extract and hash sparse features"""
        
        sparse = {}
        
        # User-based sparse features
        user_id = user_features.get('user_id', 'unknown')
        sparse['user_id'] = hash(user_id) % 10000
        
        # Item-based sparse features
        item_id = item_features.get('item_id', 'unknown')
        sparse['item_id'] = hash(item_id) % 10000
        
        category = item_features.get('category', 'unknown')
        sparse['category'] = hash(category) % 1000
        
        return sparse
    
    def _forward(
        self,
        dense_features: np.ndarray,
        sparse_features: Dict[str, int]
    ) -> float:
        """Forward pass through DLRM"""
        
        # Bottom MLP on dense features
        dense_output = self.bottom_mlp.forward(dense_features)
        
        # Embedding lookup for sparse features (simplified)
        sparse_output = np.array([
            np.sin(sparse_features['user_id'] / 10000),
            np.sin(sparse_features['item_id'] / 10000),
            np.sin(sparse_features['category'] / 1000)
        ])
        
        # Interaction: element-wise multiplication
        interaction = dense_output[:3] * sparse_output
        
        # Concatenate for top MLP
        combined = np.concatenate([dense_output, interaction])
        
        # Top MLP produces CTR prediction
        ctr_logit = self.top_mlp.forward(combined)[0]
        
        # Apply sigmoid for probability
        ctr_prediction = expit(ctr_logit)
        
        return ctr_prediction


class SimpleMLP:
    """Simple feedforward MLP for demonstration"""
    
    def __init__(self, input_dim: int, hidden_dims: List[int]):
        self.input_dim = input_dim
        self.hidden_dims = hidden_dims
        
        # Initialize weights (simplified - random initialization)
        self.weights = []
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            self.weights.append(
                np.random.randn(prev_dim, hidden_dim) * 0.01
            )
            prev_dim = hidden_dim
    
    def forward(self, x: np.ndarray) -> np.ndarray:
        """Forward pass through MLP"""
        
        # Ensure input is 1D
        if x.ndim == 0:
            x = np.array([x])
        
        activation = x
        
        for i, weight_matrix in enumerate(self.weights):
            # Matrix multiplication
            activation = np.dot(activation, weight_matrix)
            
            # ReLU activation on all but last layer
            if i < len(self.weights) - 1:
                activation = np.maximum(0, activation)
        
        return activation
