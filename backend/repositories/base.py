"""
Base Repository
Provides common database session reference for repository subclasses
"""

from sqlalchemy.orm import Session

class BaseRepository:
    """Base class for all database repositories"""
    def __init__(self, db: Session):
        self.db = db
