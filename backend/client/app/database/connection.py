"""
Database connection module for Client Service.
Manages SQLAlchemy engine and session for Aurora PostgreSQL.
"""
from abc import ABC, abstractmethod
from sqlalchemy import create_engine, event, pool
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session, Session
from contextlib import contextmanager
from typing import Generator, Optional
import logging
from app.config.settings import get_settings
from app.database.aurora_auth import get_aurora_auth_manager

Base = declarative_base()
logger = logging.getLogger(__name__)


class ISessionProvider(ABC):
    """
    Interface for database session provider.
    
    Follows Dependency Inversion Principle:
    - Defines abstraction that command handlers depend on
    - Concrete implementations can be swapped without changing command handlers
    """
    
    @abstractmethod
    def get_session(self) -> Session:
        """
        Get a database session.
        
        Returns:
            Session: SQLAlchemy database session
        """
        pass


def _get_db_password(settings) -> Optional[str]:
    """
    Get database password from appropriate source:
    1. Secrets Manager (if DB_SECRET_ARN is set) - parses JSON and extracts password
    2. IAM auth token (if USE_IAM_AUTH is True)
    3. Environment variable DB_PASSWORD (fallback) - tries to parse as JSON first
    """
    # Priority 1: Use Secrets Manager API (properly parses JSON)
    if settings.DB_SECRET_ARN:
        logger.info(f"Using Secrets Manager for DB credentials: {settings.DB_SECRET_ARN}")
        auth_mgr = get_aurora_auth_manager(settings.AWS_REGION)
        credentials = auth_mgr.get_cached_secret(settings.DB_SECRET_ARN)
        return credentials.get('password')
    
    # Priority 2: IAM authentication
    elif settings.USE_IAM_AUTH:
        logger.info("Using IAM authentication for Aurora RDS")
        auth_mgr = get_aurora_auth_manager(settings.AWS_REGION)
        token = auth_mgr.generate_iam_auth_token(
            db_hostname=settings.DB_HOST,
            port=settings.DB_PORT,
            db_username=settings.DB_USER
        )
        return token
    
    # Priority 3: Use DB_PASSWORD from environment (ECS may inject JSON string)
    elif settings.DB_PASSWORD:
        # ECS might inject entire JSON secret string, so try to parse it
        import json
        try:
            # Try parsing as JSON first
            secret_dict = json.loads(settings.DB_PASSWORD)
            if isinstance(secret_dict, dict) and 'password' in secret_dict:
                logger.info("Parsed DB_PASSWORD as JSON and extracted password field")
                return secret_dict['password']
        except (json.JSONDecodeError, TypeError):
            # Not JSON, use as-is
            pass
        
        logger.info("Using DB_PASSWORD from environment")
        return settings.DB_PASSWORD
    
    else:
        logger.error("No database password source configured")
        return None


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
        """Initialize database engine and session factory with Aurora support"""
        if self._engine is None:
            settings = get_settings()
            
            # Get password from appropriate source
            db_password = _get_db_password(settings)
            
            if not db_password:
                error_msg = (
                    f"Unable to obtain database password. "
                    f"DB_PASSWORD set: {bool(settings.DB_PASSWORD)}, "
                    f"USE_IAM_AUTH: {settings.USE_IAM_AUTH}, "
                    f"DB_SECRET_ARN: {settings.DB_SECRET_ARN}"
                )
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            logger.info(f"Database password retrieved successfully (length: {len(db_password)})")
            
            # Choose driver based on engine
            if settings.DB_ENGINE == 'postgresql':
                driver = 'postgresql+psycopg2'
            else:
                driver = 'mysql+pymysql'
            
            # Construct database URL with fetched password
            # Don't log the full URL with password for security
            database_url = f"{driver}://{settings.DB_USER}:{db_password}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
            logger.info(f"Connecting to database: {driver}://{settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
            
            # SSL/TLS configuration for Aurora
            connect_args = {}
            if settings.USE_IAM_AUTH or settings.DB_SECRET_ARN:
                # Aurora RDS requires SSL
                if settings.DB_ENGINE == 'postgresql':
                    # PostgreSQL uses sslmode parameter
                    connect_args['sslmode'] = 'require'
                else:
                    # MySQL uses ssl dict
                    connect_args['ssl'] = {'ssl_mode': 'REQUIRED'}
                logger.info(f"SSL enabled for Aurora RDS connection (engine: {settings.DB_ENGINE})")
            
            # Create engine with Aurora-optimized settings
            self._engine = create_engine(
                database_url,
                echo=settings.DEBUG,
                pool_pre_ping=True,  # Test connections before using (important for Aurora)
                pool_size=5,  # Smaller pool for Fargate (each task has its own pool)
                max_overflow=10,  # Max connections beyond pool_size
                pool_recycle=3600 if not settings.USE_IAM_AUTH else 900,  # IAM tokens valid 15 min
                pool_timeout=30,  # Timeout for getting connection from pool
                connect_args={
                    "connect_timeout": 10,  # Connection timeout in seconds
                    **connect_args
                },
                poolclass=pool.QueuePool if not settings.USE_IAM_AUTH else pool.NullPool  # NullPool for IAM
            )
            
            # For IAM auth, regenerate token on each connection
            if settings.USE_IAM_AUTH:
                @event.listens_for(self._engine, "do_connect")
                def receive_do_connect(dialect, conn_rec, cargs, cparams):
                    """Regenerate IAM token for each new connection"""
                    auth_mgr = get_aurora_auth_manager(settings.AWS_REGION)
                    new_token = auth_mgr.generate_iam_auth_token(
                        db_hostname=settings.DB_HOST,
                        port=settings.DB_PORT,
                        db_username=settings.DB_USER
                    )
                    cparams['password'] = new_token
                    logger.debug("Regenerated IAM token for new connection")
            
            # Create session factory
            session_factory = sessionmaker(bind=self._engine)
            self._session_factory = scoped_session(session_factory)
            logger.info("Database connection initialized successfully")
    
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


class SessionProvider(ISessionProvider):
    """
    Concrete implementation of ISessionProvider.
    
    Adapter that wraps the existing get_db_session() function
    to implement the ISessionProvider interface.
    """
    
    def get_session(self) -> Session:
        """
        Get a database session.
        
        Returns:
            Session: SQLAlchemy database session
        """
        return get_db_session()


def get_default_session_provider() -> ISessionProvider:
    """
    Factory function to get default session provider.
    
    Returns:
        ISessionProvider: Default session provider instance
    """
    return SessionProvider()

