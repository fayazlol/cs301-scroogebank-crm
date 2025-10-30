"""
Database connection module for Client Service.
Manages SQLAlchemy engine and session for Aurora PostgreSQL.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from contextlib import contextmanager
from typing import Generator
from app.config.settings import get_settings

Base = declarative_base()


class DatabaseConnection:
    """
    Database connection manager - Singleton pattern.
    Optimized for Aurora PostgreSQL on ECS Fargate.
    """
    _instance = None
    _engine = None
    _session_factory = None
    
    def __new__(cls):
        """Singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self):
        """Initialize database engine and session factory"""
        if self._engine is None:
            settings = get_settings()
            
            # Create connection string for PostgreSQL
            database_url = settings.database_url
            
            # Create engine with connection pooling optimized for Fargate
            self._engine = create_engine(
                database_url,
                echo=settings.DEBUG,
                pool_pre_ping=True,  # Test connections before using (important for Aurora)
                pool_size=5,  # Smaller pool for Fargate (each task has its own pool)
                max_overflow=10,  # Max connections beyond pool_size
                pool_recycle=3600,  # Recycle connections after 1 hour
                pool_timeout=30,  # Timeout for getting connection from pool
                connect_args={
                    "connect_timeout": 10,  # Connection timeout in seconds
                    "sslmode": "prefer"  # Aurora requires SSL
                }
            )
            
            # Create session factory
            session_factory = sessionmaker(bind=self._engine)
            self._session_factory = scoped_session(session_factory)
    
    @contextmanager
    def get_session(self) -> Generator:
        """
        Get database session - context manager.
        Automatically commits on success, rolls back on error.
        """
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
        """
        Get scoped session for Flask request context.
        Use this in Flask routes with request-scoped sessions.
        """
        if self._session_factory is None:
            self.initialize()
        return self._session_factory()
    
    def remove_session(self):
        """Remove scoped session (call at end of request)"""
        if self._session_factory:
            self._session_factory.remove()
    
    def close(self):
        """Close database connection and dispose of engine"""
        if self._engine:
            self._engine.dispose()


# Global database connection instance
db_connection = DatabaseConnection()


def get_db_session():
    """
    Get database session for Flask request context.
    Helper function for use in Flask routes.
    """
    return db_connection.get_scoped_session()

