from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from contextlib import contextmanager
from typing import Generator
from app.config.settings import get_settings

Base = declarative_base()

class DatabaseConnection:
    """Database connection manager - Singleton"""
    _instance = None
    _engine = None
    _session_factory = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self):
        """Initialize database engine and session factory"""
        if self._engine is None:
            settings = get_settings()
            self._engine = create_engine(
                settings.database_url,
                echo=settings.DEBUG,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600
            )
            session_factory = sessionmaker(bind=self._engine)
            self._session_factory = scoped_session(session_factory)
    
    @contextmanager
    def get_session(self) -> Generator:
        """Get database session - context manager"""
        if self._session_factory is None:
            self.initialize()
        
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_scoped_session(self):
        """Get scoped session for request context"""
        if self._session_factory is None:
            self.initialize()
        return self._session_factory()
    
    def remove_session(self):
        """Remove scoped session"""
        if self._session_factory:
            self._session_factory.remove()
    
    def close(self):
        """Close database connection"""
        if self._engine:
            self._engine.dispose()

db_connection = DatabaseConnection()

def get_db_session():
    """Get database session for Flask request context"""
    return db_connection.get_scoped_session()