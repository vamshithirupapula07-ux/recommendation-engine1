"""
Diversity Ranker
Implements Maximum Marginal Relevance (MMR) and DPP-based diversity
"""

import logging
from typing import Dict, List, Any
import numpy as np

logger = logging.getLogger(__name__)


class DiversityRanker:
    """
    Multi-objective re-ranking for diversity.
    
    Methods:
    - MMR (Maximum Marginal Relevance): Balance relevance and diversity
    - DPP (Determinantal Point Process): Select diverse subset
    """
    
    def rerank_mmr(
        self,
        candidates: List[Dict[str, Any]],
        user_features: Dict[str, Any],
        lambda_diversity: float = 0.3,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Maximum Marginal Relevance re-ranking.
        
        Balances relevance (score) and diversity (dissimilarity).
        Formula: MMR = λ * relevance - (1-λ) * diversity
        """
        
        if not candidates:
            return []
        
        # Compute embedding similarity matrix
        similarity_matrix = self._compute_similarity_matrix(candidates)
        
        # Initialize: select highest scoring item
        selected = []
        remaining = list(range(len(candidates)))
        
        if remaining:
            # Select highest score first
            best_idx = max(
                remaining,
                key=lambda i: candidates[i].get('score', 0)
            )
            selected.append(best_idx)
            remaining.remove(best_idx)
        
        # Iteratively select items maximizing MMR
        while remaining and len(selected) < top_k:
            best_mmr_idx = None
            best_mmr_score = -float('inf')
            
            for idx in remaining:
                # Relevance component
                relevance = candidates[idx].get('score', 0)
                
                # Diversity component (negative max similarity to selected)
                max_similarity = max(
                    similarity_matrix[idx][sel] for sel in selected
                ) if selected else 0
                
                diversity = -max_similarity
                
                # Combined MMR score
                mmr_score = (lambda_diversity * relevance + 
                           (1 - lambda_diversity) * diversity)
                
                if mmr_score > best_mmr_score:
                    best_mmr_score = mmr_score
                    best_mmr_idx = idx
            
            if best_mmr_idx is not None:
                selected.append(best_mmr_idx)
                remaining.remove(best_mmr_idx)
        
        # Return selected candidates in order
        result = [candidates[idx].copy() for idx in selected]
        
        # Add diversity boost to scores
        for idx, candidate_idx in enumerate(selected):
            result[idx]['diversity_boost'] = 0.1 * (1 - idx / top_k)
            result[idx]['score'] = (
                result[idx].get('score', 0) + 
                result[idx]['diversity_boost']
            )
        
        return result[:top_k]
    
    def rerank_dpp(
        self,
        candidates: List[Dict[str, Any]],
        num_samples: int = 10,
        lambda_scale: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Determinantal Point Process sampling for diversity.
        
        Selects diverse subset with probability proportional to
        determinant of similarity matrix.
        """
        
        if not candidates:
            return []
        
        # Build quality-diversity kernel
        n = min(len(candidates), num_samples * 2)
        L = self._build_dpp_kernel(candidates[:n], lambda_scale)
        
        # Greedy DPP selection
        selected_indices = self._greedy_dpp_select(L, num_samples)
        
        result = [candidates[i].copy() for i in selected_indices]
        
        # Add diversity indicators
        for candidate in result:
            candidate['dpp_selected'] = True
        
        return result
    
    def _compute_similarity_matrix(
        self,
        candidates: List[Dict[str, Any]]
    ) -> np.ndarray:
        """Compute cosine similarity matrix between candidates"""
        
        n = len(candidates)
        similarity = np.zeros((n, n))
        
        for i in range(n):
            embedding_i = np.array(
                candidates[i].get('embedding', [0] * 128)
            )
            
            for j in range(n):
                embedding_j = np.array(
                    candidates[j].get('embedding', [0] * 128)
                )
                
                # Cosine similarity
                norm_i = np.linalg.norm(embedding_i) + 1e-8
                norm_j = np.linalg.norm(embedding_j) + 1e-8
                
                similarity[i][j] = np.dot(embedding_i, embedding_j) / (norm_i * norm_j)
        
        return similarity
    
    def _build_dpp_kernel(
        self,
        candidates: List[Dict[str, Any]],
        lambda_scale: float
    ) -> np.ndarray:
        """Build DPP kernel matrix (quality × diversity)"""
        
        n = len(candidates)
        
        # Quality scores (from relevance)
        quality = np.array([
            np.sqrt(c.get('score', 0.5)) for c in candidates
        ])
        
        # Diversity matrix (normalized embeddings)
        diversity = self._compute_similarity_matrix(candidates)
        
        # DPP kernel: L[i,j] = quality[i] * quality[j] * diversity[i,j]
        L = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                L[i][j] = quality[i] * quality[j] * diversity[i][j]
        
        return L
    
    def _greedy_dpp_select(
        self,
        L: np.ndarray,
        num_select: int
    ) -> List[int]:
        """Greedy selection from DPP"""
        
        n = L.shape[0]
        selected = []
        remaining = list(range(n))
        
        for _ in range(min(num_select, n)):
            if not remaining:
                break
            
            # Select item that maximizes det(L_selected ∪ {i})
            best_idx = None
            best_det = -float('inf')
            
            for idx in remaining:
                # Compute determinant with this item added
                selected_with_idx = selected + [idx]
                L_sub = L[np.ix_(selected_with_idx, selected_with_idx)]
                
                try:
                    det = np.linalg.det(L_sub)
                except:
                    det = 0
                
                if det > best_det:
                    best_det = det
                    best_idx = idx
            
            if best_idx is not None:
                selected.append(best_idx)
                remaining.remove(best_idx)
        
        return selected
    
    def compute_intra_list_diversity(
        self,
        candidates: List[Dict[str, Any]]
    ) -> float:
        """
        Compute intra-list diversity metric.
        Average pairwise dissimilarity between recommended items.
        """
        
        if len(candidates) < 2:
            return 0.0
        
        similarity = self._compute_similarity_matrix(candidates)
        
        # Average pairwise dissimilarity
        total_dissimilarity = 0.0
        count = 0
        
        for i in range(len(candidates)):
            for j in range(i + 1, len(candidates)):
                total_dissimilarity += (1 - similarity[i][j])
                count += 1
        
        diversity = total_dissimilarity / count if count > 0 else 0.0
        
        return float(diversity)
