"""
Configuration Management
Loads environment variables and validates them using Pydantic
"""

import os
from typing import Optional
from pydantic import BaseModel, Field

class Settings(BaseModel):
    """Application settings schema and validator"""
    DATABASE_URL: str = Field(default="sqlite:///./recommendation.db")
    REDIS_HOST: str = Field(default="localhost")
    REDIS_PORT: int = Field(default=6379)
    KAFKA_BROKER: str = Field(default="localhost:9092")
    KAFKA_TOPIC_INTERACTIONS: str = Field(default="user_interactions")
    QDRANT_HOST: str = Field(default="localhost")
    QDRANT_PORT: int = Field(default=6333)
    QDRANT_COLLECTION_NAME: str = Field(default="items")
    API_PORT: int = Field(default=8000)
    LOG_LEVEL: str = Field(default="INFO")

    @classmethod
    def load(cls) -> "Settings":
        """Load settings from environment variables"""
        return cls(
            DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///./recommendation.db"),
            REDIS_HOST=os.getenv("REDIS_HOST", "localhost"),
            REDIS_PORT=int(os.getenv("REDIS_PORT", "6379")),
            KAFKA_BROKER=os.getenv("KAFKA_BROKER", "localhost:9092"),
            KAFKA_TOPIC_INTERACTIONS=os.getenv("KAFKA_TOPIC_INTERACTIONS", "user_interactions"),
            QDRANT_HOST=os.getenv("QDRANT_HOST", "localhost"),
            QDRANT_PORT=int(os.getenv("QDRANT_PORT", "6333")),
            QDRANT_COLLECTION_NAME=os.getenv("QDRANT_COLLECTION_NAME", "items"),
            API_PORT=int(os.getenv("API_PORT", "8000")),
            LOG_LEVEL=os.getenv("LOG_LEVEL", "INFO")
        )

# Global settings instance
settings = Settings.load()
