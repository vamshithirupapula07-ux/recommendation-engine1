"""
Recommendation Repository
Handles database operations for saving and retrieving recommendations
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from ..models import Recommendation
from .base import BaseRepository

class RecommendationRepository(BaseRepository):
    """Repository class for Recommendation history operations"""

    def save_batch(self, request_id: str, user_id: str, 
                   items: List[Dict[str, Any]], experiment_variant: str = "control") -> List[Recommendation]:
        """Save a batch of recommendations generated for a user"""
        saved_recs = []
        for rec in items:
            db_rec = Recommendation(
                request_id=request_id,
                user_id=user_id,
                movie_id=rec["item_id"],
                score=rec["score"],
                rank=rec["rank"],
                experiment_variant=experiment_variant,
                timestamp=datetime.utcnow()
            )
            self.db.add(db_rec)
            saved_recs.append(db_rec)
        
        self.db.commit()
        return saved_recs

    def get_latest_for_user(self, user_id: str, limit: int = 10) -> List[Recommendation]:
        """Get the most recent recommendations served to a user"""
        return self.db.query(Recommendation)\
            .filter(Recommendation.user_id == user_id)\
            .order_by(Recommendation.timestamp.desc())\
            .limit(limit)\
            .all()
