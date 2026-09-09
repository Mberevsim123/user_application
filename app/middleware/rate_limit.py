from functools import wraps
from typing import Callable, Optional, Union
from flask import request, jsonify, current_app
import time

from app.services.cache_service import CacheService
from app.core.exceptions import RateLimitExceeded
from app.config import settings


class RateLimitMiddleware:
    """Rate limiting middleware"""

    def __init__(self, app=None, cache_service=None):
        self.app = app
        self.cache = cache_service or CacheService()
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        app.before_request(self.before_request)

    def before_request(self):
        """Check rate limits before processing request"""
        # Skip rate limiting for static assets
        if request.path.startswith('/static/'):
            return

        # Apply rate limits based on route
        limit_config = self._get_rate_limit_config()

        if limit_config:
            self._check_rate_limit(limit_config)

    def _get_rate_limit_config(self) -> Optional[dict]:
        """Get rate limit configuration for current route"""
        # Default limits
        default_limit = settings.RATELIMIT.RATELIMIT_DEFAULT
        limits = {
            '/api/': '100/minute',
            '/auth/login': '5/minute',
            '/auth/register': '3/hour',
            '/auth/forgot-password': '3/hour',
            '/contact': '10/hour',
            '/admin': '30/minute'
        }

        for path_pattern, limit in limits.items():
            if request.path.startswith(path_pattern):
                return self._parse_rate_limit(limit)

        # Parse default limit
        if default_limit:
            return self._parse_rate_limit(default_limit)

        return None

    def _parse_rate_limit(self, limit_str: str) -> dict:
        """Parse rate limit string like '100/hour'"""
        parts = limit_str.split('/')
        if len(parts) != 2:
            return None

        try:
            max_requests = int(parts[0])
            time_unit = parts[1].lower()

            # Convert to seconds
            time_map = {
                'second': 1,
                'minute': 60,
                'hour': 3600,
                'day': 86400
            }

            window = time_map.get(time_unit, 3600)

            return {
                'max_requests': max_requests,
                'window': window
            }
        except:
            return None

    def _check_rate_limit(self, config: dict):
        """Check if rate limit is exceeded"""
        client_ip = self._get_client_ip()
        key = f"rate_limit:{client_ip}:{request.path}"

        # Get current count
        current = self.cache.get(key, 0)

        if current >= config['max_requests']:
            # Rate limit exceeded
            raise RateLimitExceeded(
                f"Rate limit exceeded. Max {config['max_requests']} requests per {config['window']}s"
            )

        # Increment counter
        self.cache.set(key, current + 1, config['window'])

        # Add rate limit headers
        self._add_rate_limit_headers(config, current)

    def _get_client_ip(self) -> str:
        """Get client IP address"""
        forwarded_for = request.headers.get('X-Forwarded-For')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        return request.remote_addr or '0.0.0.0'

    def _add_rate_limit_headers(self, config: dict, current: int):
        """Add rate limit headers to response"""

        @current_app.after_request
        def add_headers(response):
            response.headers['X-RateLimit-Limit'] = str(config['max_requests'])
            response.headers['X-RateLimit-Remaining'] = str(config['max_requests'] - current - 1)
            response.headers['X-RateLimit-Reset'] = str(int(time.time()) + config['window'])
            return response


def rate_limit(limit: str = None):
    """Decorator for custom rate limiting"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Parse rate limit
            if limit:
                parts = limit.split('/')
                if len(parts) == 2:
                    try:
                        max_requests = int(parts[0])
                        time_unit = parts[1].lower()

                        time_map = {
                            'second': 1,
                            'minute': 60,
                            'hour': 3600,
                            'day': 86400
                        }

                        window = time_map.get(time_unit, 3600)

                        # Check rate limit
                        client_ip = request.remote_addr
                        cache = CacheService()
                        key = f"rate_limit:{client_ip}:{request.path}"

                        current = cache.get(key, 0)
                        if current >= max_requests:
                            raise RateLimitExceeded(
                                f"Rate limit exceeded. Max {max_requests} requests per {time_unit}"
                            )

                        cache.set(key, current + 1, window)

                    except ValueError:
                        pass  # Ignore invalid limits

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def rate_limit_by_user(limit: str = '100/hour'):
    """Rate limit by user ID instead of IP"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = request.session.get('user_id', 'anonymous')

            parts = limit.split('/')
            if len(parts) == 2:
                try:
                    max_requests = int(parts[0])
                    time_unit = parts[1].lower()

                    time_map = {
                        'second': 1,
                        'minute': 60,
                        'hour': 3600,
                        'day': 86400
                    }

                    window = time_map.get(time_unit, 3600)

                    cache = CacheService()
                    key = f"rate_limit:user:{user_id}:{request.path}"

                    current = cache.get(key, 0)
                    if current >= max_requests:
                        raise RateLimitExceeded(
                            f"Rate limit exceeded. Max {max_requests} requests per {time_unit}"
                        )

                    cache.set(key, current + 1, window)

                except ValueError:
                    pass

            return f(*args, **kwargs)

        return decorated_function

    return decorator