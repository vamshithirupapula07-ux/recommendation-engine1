"""
Unit test for configuration loading and validation
"""

import os
from backend.config import Settings

def test_default_settings():
    """Test default settings match expected standard settings"""
    settings = Settings()
    assert settings.REDIS_HOST == "localhost"
    assert settings.REDIS_PORT == 6379
    assert settings.LOG_LEVEL == "INFO"

def test_load_from_env(monkeypatch):
    """Test loading settings correctly overrides values via env"""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///test_custom.db")
    monkeypatch.setenv("REDIS_HOST", "redis-test")
    monkeypatch.setenv("REDIS_PORT", "1234")
    
    settings = Settings.load()
    assert settings.DATABASE_URL == "sqlite:///test_custom.db"
    assert settings.REDIS_HOST == "redis-test"
    assert settings.REDIS_PORT == 1234
