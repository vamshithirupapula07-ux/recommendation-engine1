"""
Dependency Injection Configuration
Provides FastAPI dependency providers for database sessions and repositories
"""

from fastapi import Depends
from sqlalchemy.orm import Session
from .database import get_db
from .repositories.user_repository import UserRepository
from .repositories.movie_repository import MovieRepository
from .repositories.interaction_repository import InteractionRepository
from .repositories.recommendation_repository import RecommendationRepository

def get_user_repo(db: Session = Depends(get_db)) -> UserRepository:
    """Dependency provider for UserRepository"""
    return UserRepository(db)

def get_movie_repo(db: Session = Depends(get_db)) -> MovieRepository:
    """Dependency provider for MovieRepository"""
    return MovieRepository(db)

def get_interaction_repo(db: Session = Depends(get_db)) -> InteractionRepository:
    """Dependency provider for InteractionRepository"""
    return InteractionRepository(db)

def get_recommendation_repo(db: Session = Depends(get_db)) -> RecommendationRepository:
    """Dependency provider for RecommendationRepository"""
    return RecommendationRepository(db)
