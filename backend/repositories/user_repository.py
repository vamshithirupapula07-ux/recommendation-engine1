"""
User Repository
Handles database operations for User model
"""

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from ..models import User
from .base import BaseRepository

class UserRepository(BaseRepository):
    """Repository class for User operations"""

    def get_by_id(self, user_id: str) -> Optional[User]:
        """Fetch a user by their ID"""
        return self.db.query(User).filter(User.user_id == user_id).first()

    def create(self, user_id: str, name: Optional[str] = None, email: Optional[str] = None, 
               age: Optional[int] = None, gender: Optional[str] = None, segment: Optional[str] = None) -> User:
        """Create a new user"""
        user = User(
            user_id=user_id,
            name=name,
            email=email,
            age=age,
            gender=gender,
            segment=segment,
            is_cold_start=True,
            interaction_count=0
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user_id: str, **kwargs) -> Optional[User]:
        """Update user attributes"""
        user = self.get_by_id(user_id)
        if not user:
            return None
        
        for key, value in kwargs.items():
            if hasattr(user, key):
                setattr(user, key, value)
        
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_or_create(self, user_id: str, **kwargs) -> User:
        """Get user by ID or create if not exists"""
        user = self.get_by_id(user_id)
        if not user:
            user = self.create(user_id=user_id, **kwargs)
        return user

    def increment_interaction_count(self, user_id: str) -> Optional[User]:
        """Increment user's interaction count and update cold start status"""
        user = self.get_by_id(user_id)
        if not user:
            return None
        
        user.interaction_count += 1
        if user.interaction_count >= 5:
            user.is_cold_start = False
            
        self.db.commit()
        self.db.refresh(user)
        return user
