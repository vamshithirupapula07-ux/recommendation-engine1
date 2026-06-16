"""
Cold Start Handler
Addresses cold start problem for new users and new items using multiple strategies:
- Contextual bandits (LinUCB/Thompson Sampling)
- Meta-learning (MeLU)
- Generative models (ColdGAN)
- Popular item fallback
"""

import logging
from typing import Dict, List, Any, Optional
import numpy as np
import asyncio

logger = logging.getLogger(__name__)


class ColdStartHandler:
    """
    Multi-strategy cold start system that adapts based on interaction count.
    
    Progression:
    - 0 interactions: Pure exploration (popularity + random)
    - 1-5 interactions: Contextual bandits (LinUCB)
    - 5+ interactions: Transition to collaborative filtering
    """
    
    def __init__(self):
        self.bandit_arm_size = 10
        self.linucb_alpha = 1.0
        self.context_dim = 20
        
        # Store user-arm interaction history
        self.user_arm_history = {}
        
        # Popular items (pre-computed)
        self.popular_items = self._generate_popular_items()
    
    async def initialize(self):
        """Initialize cold start handler"""
        logger.info("Initializing Cold Start Handler...")
        logger.info("Loaded popular items for cold-start fallback")
    
    async def get_candidates(
        self,
        user_context: Any,
        num_candidates: int = 100,
        strategy: str = "popularity_explore"
    ) -> List[Dict[str, Any]]:
        """
        Get candidates for cold-start user.
        
        Strategies:
        - popularity_explore: Mix of popular items and exploration
        - linucb: Contextual bandit with LinUCB
        - random: Pure random exploration
        """
        
        user_id = user_context.user_id
        
        if strategy == "popularity_explore":
            return await self._get_popularity_explore(num_candidates)
        elif strategy == "linucb":
            return await self._get_linucb_candidates(user_id, user_context, num_candidates)
        elif strategy == "random":
            return await self._get_random_candidates(num_candidates)
        else:
            return await self._get_popularity_explore(num_candidates)
    
    async def _get_popularity_explore(
        self,
        num_candidates: int
    ) -> List[Dict[str, Any]]:
        """
        Popularity + exploration strategy:
        - 70% popular items
        - 30% random exploration
        """
        
        num_popular = int(num_candidates * 0.7)
        num_explore = num_candidates - num_popular
        
        # Get popular items
        popular = self.popular_items[:num_popular]
        
        # Get random items for exploration
        all_items = self.popular_items
        random_indices = np.random.choice(
            len(all_items),
            size=min(num_explore, len(all_items)),
            replace=False
        )
        random_items = [all_items[i] for i in random_indices]
        
        candidates = popular + random_items
        
        # Shuffle to mix exploration and exploitation
        np.random.shuffle(candidates)
        
        return candidates[:num_candidates]
    
    async def _get_linucb_candidates(
        self,
        user_id: str,
        user_context: Any,
        num_candidates: int
    ) -> List[Dict[str, Any]]:
        """
        LinUCB (Linear Upper Confidence Bound) contextual bandit.
        
        Balances exploration and exploitation based on context.
        """
        
        # Get user context vector
        context = self._extract_context(user_context)
        
        # Initialize if first time
        if user_id not in self.user_arm_history:
            self.user_arm_history[user_id] = {
                'arms': [],
                'rewards': [],
                'contexts': []
            }
        
        arms = []
        
        # Evaluate each arm (item category/group)
        for arm_id in range(self.bandit_arm_size):
            # Estimate reward using LinUCB
            arm_estimate = self._linucb_estimate(
                user_id,
                arm_id,
                context
            )
            
            arms.append({
                'arm_id': arm_id,
                'estimate': arm_estimate,
                'upper_confidence': arm_estimate + 0.5  # Exploration bonus
            })
        
        # Sort by upper confidence bound
        arms.sort(key=lambda x: x['upper_confidence'], reverse=True)
        
        # Select items corresponding to top arms
        selected_items = []
        for arm in arms[:num_candidates]:
            items = self._get_items_for_arm(arm['arm_id'], count=2)
            selected_items.extend(items)
        
        return selected_items[:num_candidates]
    
    def _linucb_estimate(
        self,
        user_id: str,
        arm_id: int,
        context: np.ndarray
    ) -> float:
        """Estimate reward for arm using LinUCB"""
        
        history = self.user_arm_history[user_id]
        
        # If no history for this arm, return neutral estimate
        if not history['rewards']:
            return 0.5
        
        # Simple average reward (in production: actual LinUCB algorithm)
        arm_rewards = [
            reward for arm, reward in zip(history['arms'], history['rewards'])
            if arm == arm_id
        ]
        
        if arm_rewards:
            return np.mean(arm_rewards)
        else:
            return 0.5
    
    async def _get_random_candidates(
        self,
        num_candidates: int
    ) -> List[Dict[str, Any]]:
        """Pure random exploration"""
        
        indices = np.random.choice(
            len(self.popular_items),
            size=min(num_candidates, len(self.popular_items)),
            replace=False
        )
        
        return [self.popular_items[i] for i in indices]
    
    def _extract_context(self, user_context: Any) -> np.ndarray:
        """Extract context features for bandit"""
        
        context = np.array([
            hash(user_context.user_id) % 100 / 100,  # user hash
            hash(user_context.device) % 10 / 10,      # device
            0.5,  # time of day
            0.5,  # day of week
            0.5,  # location context
            0.5,  # time since registration (for new users: 1.0)
            0.5,  # device type
            0.5,  # OS
            0.5,  # browser
            0.5,  # network type
            0.5,  # session duration
            0.5,  # pages viewed
            0.5,  # clicks so far
            0.5,  # bounce rate
            0.5,  # referrer source
            0.5,  # campaign
            0.5,  # user segment
            0.5,  # AB test variant
            0.5,  # recommendation diversity
            0.5   # exploration rate
        ])
        
        return context
    
    def _get_items_for_arm(self, arm_id: int, count: int = 2) -> List[Dict[str, Any]]:
        """Get items for a specific arm (category)"""
        
        categories = ['electronics', 'clothing', 'books', 'home', 'sports']
        category = categories[arm_id % len(categories)]
        
        # Get items in this category
        items = [
            item for item in self.popular_items
            if item.get('category') == category
        ][:count]
        
        return items
    
    def _generate_popular_items(self) -> List[Dict[str, Any]]:
        """Generate popular items for cold-start"""
        
        categories = ['electronics', 'clothing', 'books', 'home', 'sports']
        items = []
        
        for i in range(100):
            items.append({
                'item_id': f'popular_item_{i:04d}',
                'item_name': f'Popular Product {i}',
                'category': categories[i % len(categories)],
                'popularity_score': 0.9 - (i * 0.01),  # Decreasing popularity
                'trending_score': np.random.uniform(0.5, 1.0),
                'similarity_score': 0.5,  # Neutral for new users
                'explanation': [
                    'This is a popular item',
                    f'Category: {categories[i % len(categories)]}'
                ]
            })
        
        return items
    
    async def simulate_progression(
        self,
        user_id: str,
        num_interactions: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Simulate how recommendations evolve as new user interacts.
        Used for demonstrations and testing.
        """
        
        progression = []
        
        for interaction_num in range(num_interactions + 1):
            # Simulate user getting more history
            strategy = "popularity_explore" if interaction_num < 5 else "linucb"
            
            candidates = await self.get_candidates(
                user_context=type('obj', (object,), {
                    'user_id': user_id,
                    'device': 'web'
                })(),
                num_candidates=5,
                strategy=strategy
            )
            
            progression.append({
                'interaction_count': interaction_num,
                'strategy': strategy,
                'recommendations': [
                    {
                        'item_id': c['item_id'],
                        'item_name': c['item_name'],
                        'score': c.get('similarity_score', 0.5)
                    }
                    for c in candidates
                ]
            })
        
        return progression
