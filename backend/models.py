"""
SQLAlchemy Database Models
Defines schema for Users, Movies, Ratings, Interactions, Recommendations, and Experiments
"""

from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    """User Model"""
    __tablename__ = "users"

    user_id = Column(String(100), primary_key=True, index=True)
    name = Column(String(100), nullable=True)
    email = Column(String(150), nullable=True)
    age = Column(Integer, nullable=True)
    gender = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_cold_start = Column(Boolean, default=True)
    interaction_count = Column(Integer, default=0)
    segment = Column(String(50), nullable=True)

    # Relationships
    interactions = relationship("Interaction", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")


class Movie(Base):
    """Movie/Item Model"""
    __tablename__ = "items"  # maps to 'items' in DB/init.sql, also referred to as movies

    movie_id = Column(String(100), primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    genres = Column(String(255), nullable=True)
    release_year = Column(Integer, nullable=True)
    provider_id = Column(String(100), nullable=True)
    popularity_score = Column(Float, default=0.5)
    trending_score = Column(Float, default=0.5)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    interactions = relationship("Interaction", back_populates="movie", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="movie", cascade="all, delete-orphan")


class Rating(Base):
    """Rating Model"""
    __tablename__ = "ratings"

    user_id = Column(String(100), ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    movie_id = Column(String(100), ForeignKey("items.movie_id", ondelete="CASCADE"), primary_key=True)
    rating = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        PrimaryKeyConstraint("user_id", "movie_id"),
    )


class Interaction(Base):
    """User-Movie Interaction Model"""
    __tablename__ = "interactions"

    interaction_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(String(100), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    movie_id = Column(String(100), ForeignKey("items.movie_id", ondelete="CASCADE"), nullable=False)
    session_id = Column(String(100), nullable=True)
    interaction_type = Column(String(50), nullable=False)  # 'click', 'view', 'purchase', 'rating'
    watch_time = Column(Float, nullable=True)  # time in seconds
    timestamp = Column(DateTime, default=datetime.utcnow)
    value = Column(Float, nullable=True)  # optional numeric value (e.g. rating value)

    # Relationships
    user = relationship("User", back_populates="interactions")
    movie = relationship("Movie", back_populates="interactions")


class Recommendation(Base):
    """Recommendation Session Model"""
    __tablename__ = "recommendations"

    recommendation_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    request_id = Column(String(200), nullable=True)
    user_id = Column(String(100), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    movie_id = Column(String(100), ForeignKey("items.movie_id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)
    experiment_variant = Column(String(50), default="control")
    timestamp = Column(DateTime, default=datetime.utcnow)  # maps to timestamp or generated_at

    # Relationships
    user = relationship("User", back_populates="recommendations")
    movie = relationship("Movie", back_populates="recommendations")


class Experiment(Base):
    """A/B Testing Experiment Model"""
    __tablename__ = "experiments"

    experiment_id = Column(String(100), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    control_variant = Column(String(50), nullable=False)
    treatment_variant = Column(String(50), nullable=False)
    traffic_split = Column(Float, default=0.5)  # control/treatment split percentage
    primary_metric = Column(String(100), nullable=False)
    status = Column(String(50), default="active")  # 'active', 'completed', 'paused'
    created_at = Column(DateTime, default=datetime.utcnow)
