"""
Interaction Repository
Handles database operations for User-Movie Interactions
"""

from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..models import Interaction
from .base import BaseRepository

class InteractionRepository(BaseRepository):
    """Repository class for Interaction operations"""

    def create(self, user_id: str, movie_id: str, interaction_type: str,
               session_id: Optional[str] = None, watch_time: Optional[float] = None,
               value: Optional[float] = None, timestamp: Optional[datetime] = None) -> Interaction:
        """Record a new interaction event"""
        if timestamp is None:
            timestamp = datetime.utcnow()
            
        interaction = Interaction(
            user_id=user_id,
            movie_id=movie_id,
            interaction_type=interaction_type,
            session_id=session_id,
            watch_time=watch_time,
            value=value,
            timestamp=timestamp
        )
        self.db.add(interaction)
        self.db.commit()
        self.db.refresh(interaction)
        return interaction

    def get_by_user(self, user_id: str, limit: int = 20) -> List[Interaction]:
        """Fetch latest interactions for a user"""
        return self.db.query(Interaction)\
            .filter(Interaction.user_id == user_id)\
            .order_by(Interaction.timestamp.desc())\
            .limit(limit)\
            .all()

    def get_by_movie(self, movie_id: str, limit: int = 20) -> List[Interaction]:
        """Fetch latest interactions for a movie"""
        return self.db.query(Interaction)\
            .filter(Interaction.movie_id == movie_id)\
            .order_by(Interaction.timestamp.desc())\
            .limit(limit)\
            .all()

    def get_recent_count(self, user_id: str, since_hours: int = 24) -> int:
        """Count interactions by a user in the last N hours"""
        cutoff = datetime.utcnow() - timedelta(hours=since_hours)
        return self.db.query(Interaction)\
            .filter(Interaction.user_id == user_id, Interaction.timestamp >= cutoff)\
            .count()
