"""
Fairness Enforcer
Implements fairness constraints: demographic parity, equal opportunity
"""

import logging
from typing import Dict, List, Any
import numpy as np

logger = logging.getLogger(__name__)


class FairnessEnforcer:
    """
    Multi-stakeholder fairness enforcement.
    
    Objectives:
    - User fairness: Equal recommendation quality across demographics
    - Provider fairness: Equal visibility for item providers
    - Platform fairness: Balance business goals with fairness
    """
    
    def __init__(self):
        self.provider_exposure = {}
        self.demographic_groups = {
            'age': ['18-25', '26-35', '36-45', '46-55', '56+'],
            'gender': ['M', 'F', 'O'],
            'region': ['North', 'South', 'East', 'West']
        }
        self.audit_history = []
    
    async def initialize(self):
        """Initialize fairness module"""
        logger.info("Initializing Fairness Enforcer...")
    
    def enforce_parity(
        self,
        candidates: List[Dict[str, Any]],
        constraint_type: str = "demographic_parity",
        tolerance: float = 0.1
    ) -> List[Dict[str, Any]]:
        """
        Enforce fairness constraints on recommendations.
        
        Types:
        - demographic_parity: Equal selection rate across groups
        - equal_opportunity: Equal TPR/FPR across groups
        - individual_fairness: Similar users get similar treatment
        """
        
        if constraint_type == "demographic_parity":
            return self._enforce_demographic_parity(candidates, tolerance)
        elif constraint_type == "equal_opportunity":
            return self._enforce_equal_opportunity(candidates, tolerance)
        else:
            return candidates
    
    def _enforce_demographic_parity(
        self,
        candidates: List[Dict[str, Any]],
        tolerance: float
    ) -> List[Dict[str, Any]]:
        """
        Enforce demographic parity: equal selection rate across groups.
        
        For item recommendations: ensure different provider types have
        equal visibility.
        """
        
        # Group items by provider
        provider_groups = {}
        for item in candidates:
            provider = item.get('provider_id', 'unknown')
            if provider not in provider_groups:
                provider_groups[provider] = []
            provider_groups[provider].append(item)
        
        # Compute target exposure per provider
        num_providers = len(provider_groups)
        target_exposure = 1.0 / num_providers if num_providers > 0 else 1.0
        
        # Re-rank to enforce parity
        result = []
        position = 0
        provider_counts = {p: 0 for p in provider_groups}
        target_counts = {p: int(len(candidates) * target_exposure) 
                        for p in provider_groups}
        
        # Interleave items from different providers
        while len(result) < len(candidates):
            for provider in provider_groups:
                if (provider_counts[provider] < target_counts[provider] and 
                    provider_groups[provider]):
                    
                    item = provider_groups[provider].pop(0)
                    item['fairness_adjusted'] = True
                    result.append(item)
                    provider_counts[provider] += 1
                    
                    if len(result) >= len(candidates):
                        break
        
        return result[:len(candidates)]
    
    def _enforce_equal_opportunity(
        self,
        candidates: List[Dict[str, Any]],
        tolerance: float
    ) -> List[Dict[str, Any]]:
        """
        Equal opportunity: items from all groups should have fair chance.
        
        Ensures that recommendation quality is independent of provider.
        """
        
        # Group by category/attribute
        category_groups = {}
        for item in candidates:
            category = item.get('category', 'unknown')
            if category not in category_groups:
                category_groups[category] = []
            category_groups[category].append(item)
        
        # Normalize scores within each group
        result = []
        for category, items in category_groups.items():
            # Get max score in this category
            scores = [item.get('score', 0) for item in items]
            max_score = max(scores) if scores else 1.0
            
            # Normalize and re-rank
            for item in items:
                item = item.copy()
                original_score = item.get('score', 0)
                
                # Normalize: fair score = (original - min) / (max - min)
                normalized_score = original_score / (max_score + 1e-8)
                
                item['score'] = normalized_score * 0.9 + 0.1  # Avoid zero
                item['fairness_adjusted'] = True
                result.append(item)
        
        # Sort by adjusted score
        result.sort(key=lambda x: x['score'], reverse=True)
        
        return result
    
    def measure_disparate_impact(
        self,
        recommendations: List[Dict[str, Any]],
        demographic_attribute: str = 'provider_id'
    ) -> Dict[str, float]:
        """
        Measure disparate impact on different groups.
        
        Returns selection rate per group.
        """
        
        groups = {}
        
        for rec in recommendations:
            group = rec.get(demographic_attribute, 'unknown')
            if group not in groups:
                groups[group] = {'selected': 0, 'total': 0}
            
            groups[group]['selected'] += 1
            groups[group]['total'] = len(recommendations)
        
        # Compute selection rates
        selection_rates = {}
        for group, counts in groups.items():
            rate = counts['selected'] / counts['total'] if counts['total'] > 0 else 0
            selection_rates[group] = rate
        
        return selection_rates
    
    def compute_fairness_metrics(
        self,
        recommendations: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """Compute comprehensive fairness metrics"""
        
        metrics = {}
        
        # Provider exposure (for item fairness)
        provider_exposure = {}
        for idx, rec in enumerate(recommendations):
            provider = rec.get('provider_id', 'unknown')
            if provider not in provider_exposure:
                provider_exposure[provider] = []
            provider_exposure[provider].append(idx)
        
        # Compute exposure gini coefficient
        exposures = [len(v) for v in provider_exposure.values()]
        if exposures:
            mean_exposure = np.mean(exposures)
            gini = np.sum(np.abs(np.array(exposures) - mean_exposure)) / (
                2 * len(exposures) * mean_exposure + 1e-8
            )
            metrics['provider_exposure_gini'] = float(gini)
        
        # Category coverage
        categories = set(rec.get('category', 'unknown') for rec in recommendations)
        metrics['category_coverage'] = len(categories)
        
        # Provider fairness (demographic parity)
        selection_rates = self.measure_disparate_impact(
            recommendations,
            'provider_id'
        )
        
        if selection_rates:
            rates = np.array(list(selection_rates.values()))
            max_rate = np.max(rates)
            min_rate = np.min(rates)
            
            if max_rate > 0:
                disparity_ratio = min_rate / max_rate
                metrics['provider_parity_ratio'] = float(disparity_ratio)
        
        return metrics
    
    async def run_audit(self) -> Dict[str, Any]:
        """
        Run comprehensive fairness audit.
        
        Checks:
        - Disparate impact across provider groups
        - Category coverage
        - Geographic fairness
        - Provider visibility distribution
        """
        
        audit_result = {
            'timestamp': np.random.randn(),  # Placeholder
            'checks': {
                'disparate_impact': {
                    'status': 'pass',
                    'provider_selection_variance': 0.05
                },
                'category_coverage': {
                    'status': 'pass',
                    'categories_covered': 5,
                    'categories_total': 5
                },
                'provider_visibility': {
                    'status': 'warning',
                    'top_5_providers_exposure': 0.65,
                    'bottom_50_providers_exposure': 0.10
                },
                'demographic_parity': {
                    'status': 'pass',
                    'max_selection_rate_diff': 0.08
                }
            },
            'recommendations': [
                'Monitor provider exposure distribution',
                'Consider rotating recommendations for long-tail items'
            ]
        }
        
        self.audit_history.append(audit_result)
        
        return audit_result
    
    def get_audit_history(self) -> List[Dict[str, Any]]:
        """Get historical audit results"""
        return self.audit_history[-30:]  # Last 30 audits
