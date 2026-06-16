"""
Integration tests for FastAPI endpoints
"""

import pytest

def test_health_endpoint(client):
    """Test health check returns 200 OK and healthy status"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_user_creation_endpoint(client):
    """Test POST /users creates user successfully"""
    payload = {
        "user_id": "integration_user_1",
        "name": "Alice Smith",
        "email": "alice@example.com",
        "age": 25,
        "gender": "female",
        "segment": "new_user"
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["user_id"] == "integration_user_1"


def test_movie_creation_endpoint(client):
    """Test POST /movies creates item successfully"""
    payload = {
        "movie_id": "integration_movie_1",
        "title": "Interstellar",
        "genres": "Sci-Fi|Adventure",
        "release_year": 2014,
        "provider_id": "netflix"
    }
    response = client.post("/movies", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["movie_id"] == "integration_movie_1"


def test_rating_creation_endpoint(client):
    """Test POST /ratings creates a user rating"""
    # Create user and movie first
    client.post("/users", json={"user_id": "user_rating_test", "name": "Rater"})
    client.post("/movies", json={"movie_id": "movie_rating_test", "title": "Inception"})

    payload = {
        "user_id": "user_rating_test",
        "movie_id": "movie_rating_test",
        "rating": 4.5
    }
    response = client.post("/ratings", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "interaction_id" in data


def test_recommend_endpoint_cold_start(client):
    """Test POST /recommend for a cold start user"""
    # Create cold start user
    client.post("/users", json={"user_id": "user_cold_start_test", "name": "Cold Start"})

    payload = {
        "user_context": {
            "user_id": "user_cold_start_test",
            "session_id": "session_cold",
            "device": "mobile",
            "location": "US"
        },
        "num_recommendations": 5,
        "diversity_weight": 0.2
    }
    response = client.post("/recommend", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "user_cold_start_test"
    assert len(data["recommendations"]) == 5
    assert data["experiment_variant"] in ["control", "treatment"]
    assert data["cache_hit"] is False


def test_track_endpoint(client):
    """Test POST /track logs user interaction event"""
    payload = {
        "user_id": "user_track_test",
        "session_id": "session_track_123",
        "item_id": "item_track_abc",
        "interaction_type": "click",
        "timestamp": 1600000000.0,
        "value": 1.0
    }
    response = client.post("/track", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "recorded"
    assert "event_id" in data
