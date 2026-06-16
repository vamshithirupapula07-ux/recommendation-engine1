"""
Unit tests for Database Repositories
"""

import pytest
from backend.repositories.user_repository import UserRepository
from backend.repositories.movie_repository import MovieRepository
from backend.repositories.interaction_repository import InteractionRepository

def test_user_repository_crud(db_session):
    """Test user creation, retrieval, updates, and get_or_create"""
    user_repo = UserRepository(db_session)
    
    # Test Create
    user = user_repo.create(
        user_id="test_user_1",
        name="John Doe",
        email="john@example.com",
        age=30,
        gender="male",
        segment="active"
    )
    assert user.user_id == "test_user_1"
    assert user.name == "John Doe"
    assert user.is_cold_start is True
    
    # Test Retrieve
    fetched = user_repo.get_by_id("test_user_1")
    assert fetched is not None
    assert fetched.email == "john@example.com"
    
    # Test Update
    updated = user_repo.update("test_user_1", name="Jane Doe", age=31)
    assert updated.name == "Jane Doe"
    assert updated.age == 31
    
    # Test increment interaction count
    user_repo.increment_interaction_count("test_user_1")
    assert fetched.interaction_count == 1
    
    # Update count to 5 to trigger cold start update
    for _ in range(4):
        user_repo.increment_interaction_count("test_user_1")
    assert fetched.is_cold_start is False


def test_movie_repository_crud(db_session):
    """Test movie creation, retrieval, and scores updates"""
    movie_repo = MovieRepository(db_session)
    
    # Test Create
    movie = movie_repo.create(
        movie_id="movie_101",
        title="Inception",
        genres="Sci-Fi|Action",
        release_year=2010
    )
    assert movie.movie_id == "movie_101"
    assert movie.title == "Inception"
    assert movie.popularity_score == 0.5
    
    # Test Get
    fetched = movie_repo.get_by_id("movie_101")
    assert fetched is not None
    
    # Test update scores
    movie_repo.update_scores("movie_101", popularity_score=0.9, trending_score=0.8)
    assert fetched.popularity_score == 0.9
    assert fetched.trending_score == 0.8


def test_interaction_repository_crud(db_session):
    """Test recording interactions and queries"""
    user_repo = UserRepository(db_session)
    movie_repo = MovieRepository(db_session)
    interaction_repo = InteractionRepository(db_session)
    
    # Setup test models
    user_repo.create(user_id="user_200", name="Bob")
    movie_repo.create(movie_id="movie_200", title="The Matrix")
    
    # Record click
    interaction = interaction_repo.create(
        user_id="user_200",
        movie_id="movie_200",
        interaction_type="click",
        session_id="session_xyz"
    )
    assert interaction.interaction_id is not None
    assert interaction.interaction_type == "click"
    
    # Get user interactions
    history = interaction_repo.get_by_user("user_200")
    assert len(history) == 1
    assert history[0].movie_id == "movie_200"
    
    # Recent count
    count = interaction_repo.get_recent_count("user_200", since_hours=1)
    assert count == 1
