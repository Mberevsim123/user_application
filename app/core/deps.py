from typing import Generator, Optional, Any
from functools import lru_cache
from contextlib import contextmanager
import time

from flask import Request, Session, current_app, g
from sqlalchemy.orm import Session as SQLSession
from sqlalchemy import text

from app.database.db import db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.config import settings


# Lazy import to avoid circular dependency
def get_user_model():
    from models.user_model import User
    return User


@contextmanager
def get_db() -> Generator[SQLSession, None, None]:
    """Context manager for database sessions with automatic cleanup"""
    session = db.session
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db_session() -> Generator[SQLSession, None, None]:
    """Dependency for database session with performance monitoring"""
    start_time = time.time()
    session = db.session

    try:
        if settings.DATABASE.DATABASE_QUERY_TIMEOUT:
            try:
                session.execute(text(f"SET statement_timeout = {settings.DATABASE.DATABASE_QUERY_TIMEOUT * 1000}"))
            except:
                pass

        yield session
        session.commit()

        query_time = (time.time() - start_time) * 1000
        if query_time > 1000:
            current_app.logger.warning(f"Slow database query: {query_time:.2f}ms")

    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# Placeholder cache service - will be implemented in Phase 2
class CacheService:
    """Simple cache service placeholder"""

    def __init__(self):
        self._cache = {}

    def get(self, key: str, default: Any = None) -> Any:
        return self._cache.get(key, default)

    def set(self, key: str, value: Any, timeout: int = 300) -> None:
        self._cache[key] = value

    def delete(self, key: str) -> None:
        self._cache.pop(key, None)


@lru_cache(maxsize=1)
def get_cache_service() -> CacheService:
    """Singleton cache service"""
    return CacheService()


def get_current_user(session: Session) -> Optional[Any]:
    """Get current authenticated user with caching"""
    user_id = session.get('user_id')
    if not user_id:
        return None

    if hasattr(g, 'current_user') and g.current_user and g.current_user.id == user_id:
        return g.current_user

    User = get_user_model()
    user = User.query.get(user_id)
    if user:
        g.current_user = user

    return user


def get_current_active_user(session: Session) -> Any:
    """Get current active user or raise exception"""
    user = get_current_user(session)
    if not user:
        raise AuthenticationError("User not authenticated")

    if not user.is_active:
        raise AuthenticationError("User account is inactive")

    return user


def get_admin_user(session: Session) -> Any:
    """Get admin user or raise exception"""
    user = get_current_active_user(session)
    if not user.is_admin:
        raise AuthorizationError("Admin privileges required")
    return user


def get_request_id(request: Request) -> str:
    """Get unique request ID for tracing"""
    return request.headers.get('X-Request-ID', '')


def get_client_ip(request: Request) -> str:
    """Get client IP address with proxy support"""
    forwarded_for = request.headers.get('X-Forwarded-For')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.remote_addr or '0.0.0.0'


def get_user_agent(request: Request) -> str:
    """Get user agent from request"""
    return request.headers.get('User-Agent', '')


def get_device_type(request: Request) -> str:
    """Detect device type from user agent"""
    user_agent = request.headers.get('User-Agent', '').lower()

    if 'mobile' in user_agent:
        return 'mobile'
    elif 'tablet' in user_agent:
        return 'tablet'
    elif 'bot' in user_agent or 'crawler' in user_agent:
        return 'bot'
    else:
        return 'desktop'


class Dependencies:
    """Container for common dependencies"""

    @staticmethod
    def get_settings():
        """Get application settings"""
        return settings

    @staticmethod
    def get_cache():
        """Get cache service"""
        return get_cache_service()

    @staticmethod
    def get_current_user(session: Session):
        """Get current user"""
        return get_current_user(session)

    @staticmethod
    def get_current_active_user(session: Session):
        """Get current active user"""
        return get_current_active_user(session)

    @staticmethod
    def get_admin_user(session: Session):
        """Get admin user"""
        return get_admin_user(session)