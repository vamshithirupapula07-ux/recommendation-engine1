"""
Movie Repository
Handles database operations for Movie/Item model
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from ..models import Movie
from .base import BaseRepository

class MovieRepository(BaseRepository):
    """Repository class for Movie/Item operations"""

    def get_by_id(self, movie_id: str) -> Optional[Movie]:
        """Fetch movie by ID"""
        return self.db.query(Movie).filter(Movie.movie_id == movie_id).first()

    def create(self, movie_id: str, title: str, genres: Optional[str] = None, 
               release_year: Optional[int] = None, provider_id: Optional[str] = None,
               popularity_score: float = 0.5, trending_score: float = 0.5) -> Movie:
        """Create a new movie"""
        movie = Movie(
            movie_id=movie_id,
            title=title,
            genres=genres,
            release_year=release_year,
            provider_id=provider_id,
            popularity_score=popularity_score,
            trending_score=trending_score
        )
        self.db.add(movie)
        self.db.commit()
        self.db.refresh(movie)
        return movie

    def get_or_create(self, movie_id: str, title: str, **kwargs) -> Movie:
        """Get movie by ID or create if not exists"""
        movie = self.get_by_id(movie_id)
        if not movie:
            movie = self.create(movie_id=movie_id, title=title, **kwargs)
        return movie

    def update_scores(self, movie_id: str, popularity_score: Optional[float] = None, 
                      trending_score: Optional[float] = None) -> Optional[Movie]:
        """Update popularity and trending scores"""
        movie = self.get_by_id(movie_id)
        if not movie:
            return None
        
        if popularity_score is not None:
            movie.popularity_score = popularity_score
        if trending_score is not None:
            movie.trending_score = trending_score
            
        self.db.commit()
        self.db.refresh(movie)
        return movie

    def get_top_popular(self, limit: int = 10) -> List[Movie]:
        """Get top popular movies ordered by popularity score"""
        return self.db.query(Movie).order_by(Movie.popularity_score.desc()).limit(limit).all()

    def get_top_trending(self, limit: int = 10) -> List[Movie]:
        """Get top trending movies ordered by trending score"""
        return self.db.query(Movie).order_by(Movie.trending_score.desc()).limit(limit).all()
