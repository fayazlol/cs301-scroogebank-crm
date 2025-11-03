from sqlalchemy import create_engine, event, pool
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from contextlib import contextmanager
from typing import Generator, Optional
import logging
from app.config.settings import get_settings
from app.database.aurora_auth import get_aurora_auth_manager

Base = declarative_base()
logger = logging.getLogger(__name__)


def _get_db_password(settings) -> Optional[str]:
    """
    Get database password from appropriate source:
    1. Secrets Manager (if DB_SECRET_ARN is set)
    2. IAM auth token (if USE_IAM_AUTH is True)
    3. Environment variable DB_PASSWORD (fallback)
    """
    if settings.DB_SECRET_ARN:
        logger.info(f"Using Secrets Manager for DB credentials: {settings.DB_SECRET_ARN}")
        auth_mgr = get_aurora_auth_manager(settings.AWS_REGION)
        credentials = auth_mgr.get_cached_secret(settings.DB_SECRET_ARN)
        return credentials.get('password')
    
    elif settings.USE_IAM_AUTH:
        logger.info("Using IAM authentication for Aurora RDS")
        auth_mgr = get_aurora_auth_manager(settings.AWS_REGION)
        token = auth_mgr.generate_iam_auth_token(
            db_hostname=settings.DB_HOST,
            port=settings.DB_PORT,
            db_username=settings.DB_USER
        )
        return token
    
    else:
        logger.info("Using DB_PASSWORD from environment")
        return settings.DB_PASSWORD


class DatabaseConnection:
    """Database connection manager - Singleton with Aurora RDS support"""
    _instance = None
    _engine = None
    _session_factory = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def initialize(self):
        """Initialize database engine and session factory with Aurora support"""
        if self._engine is None:
            settings = get_settings()
            
            # Get password from appropriate source
            db_password = _get_db_password(settings)
            
            # Choose driver based on engine
            if settings.DB_ENGINE == 'postgresql':
                driver = 'postgresql+psycopg2'
            else:
                driver = 'mysql+pymysql'
            
            # Construct database URL with fetched password
            if db_password:
                database_url = f"{driver}://{settings.DB_USER}:{db_password}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
            else:
                raise ValueError("Unable to obtain database password from any configured source")
            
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
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20,
                pool_recycle=3600 if not settings.USE_IAM_AUTH else 900,  # IAM tokens valid 15 min
                connect_args=connect_args,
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
            
            session_factory = sessionmaker(bind=self._engine)
            self._session_factory = scoped_session(session_factory)
            logger.info("Database connection initialized successfully")
    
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