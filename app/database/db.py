from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData, event, Engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import QueuePool
import logging
from contextlib import contextmanager
from typing import Generator

from app.config import settings

naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}

metadata = MetaData(naming_convention=naming_convention)
Base = declarative_base(metadata=metadata)

db = SQLAlchemy(
    model_class=Base,
    session_options={
        'expire_on_commit': False,
        'autoflush': False,
        'autocommit': False
    }
)


class DatabaseManager:
    """Database manager with advanced features"""

    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize database with application"""
        app.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE.DATABASE_URL
        app.config['SQLALCHEMY_POOL_SIZE'] = settings.DATABASE.DATABASE_POOL_SIZE
        app.config['SQLALCHEMY_MAX_OVERFLOW'] = settings.DATABASE.DATABASE_MAX_OVERFLOW
        app.config['SQLALCHEMY_POOL_TIMEOUT'] = settings.DATABASE.DATABASE_POOL_TIMEOUT
        app.config['SQLALCHEMY_POOL_RECYCLE'] = settings.DATABASE.DATABASE_POOL_RECYCLE
        app.config['SQLALCHEMY_ECHO'] = settings.DATABASE.DATABASE_ECHO
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        if settings.DATABASE.DATABASE_URL.startswith("postgresql://"):
            app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
                'connect_args': {
                    'connect_timeout': settings.DATABASE.DATABASE_CONNECT_TIMEOUT
                }
            }

        db.init_app(app)
        self._setup_event_listeners()

        if app.config.get('CREATE_TABLES', False):
            self.create_tables()

    def _setup_event_listeners(self):
        """Setup SQLAlchemy event listeners"""

        @event.listens_for(Engine, "connect")
        def set_connection_options(dbapi_connection, connection_record):
            """Set connection options for performance"""
            if 'postgresql' in settings.DATABASE.DATABASE_URL:
                cursor = dbapi_connection.cursor()
                cursor.execute("SET statement_timeout = '30s'")
                cursor.execute("SET idle_in_transaction_session_timeout = '60s'")
                cursor.close()

        @event.listens_for(Engine, "checkout")
        def reset_connection(dbapi_connection, connection_record, connection_proxy):
            """Reset connection state on checkout"""
            try:
                if hasattr(dbapi_connection, 'rollback'):
                    dbapi_connection.rollback()
            except:
                pass

    def create_tables(self):
        """Create all tables if they don't exist"""
        db.create_all()
        logging.info("Database tables created/verified")

    @contextmanager
    def session_scope(self) -> Generator:
        """Provide a transactional scope for database operations"""
        session = db.session
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logging.error(f"Database transaction failed: {str(e)}")
            raise
        finally:
            session.close()

    def execute_raw_sql(self, sql: str, params: dict = None):
        """Execute raw SQL with parameters"""
        with self.session_scope() as session:
            result = session.execute(sql, params or {})
            return result

    def get_pool_status(self) -> dict:
        """Get connection pool status"""
        engine = db.engine
        pool = engine.pool if hasattr(engine, 'pool') else None

        if not pool:
            return {}

        return {
            'size': pool.size(),
            'checked_in': pool.checkedin(),
            'overflow': pool.overflow(),
            'total': pool.total()
        }


db_manager = DatabaseManager()


def get_db() -> Generator:
    """Dependency for database session"""
    with db_manager.session_scope() as session:
        yield session


__all__ = ['db', 'Base', 'db_manager', 'get_db']
