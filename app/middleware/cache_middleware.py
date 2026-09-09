from functools import wraps
from typing import Callable, Optional, Union
from flask import request, jsonify, current_app, make_response
import hashlib
import json

from app.services.cache_service import CacheService
from config import settings


class CacheMiddleware:
    """Caching middleware for responses"""

    def __init__(self, app=None, cache_service=None):
        self.app = app
        self.cache = cache_service or CacheService()
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        app.before_request(self.before_request)
        app.after_request(self.after_request)

    def before_request(self):
        """Process request before hitting route"""
        # Check if request should be cached
        if not self._should_cache():
            return

        # Generate cache key
        cache_key = self._generate_cache_key()

        # Try to get cached response
        cached_response = self.cache.get(cache_key)
        if cached_response:
            response = make_response(cached_response)
            response.headers['X-Cache'] = 'HIT'
            return response

    def after_request(self, response):
        """Process response after route"""
        # Cache GET requests that are successful
        if (request.method == 'GET' and
                response.status_code == 200 and
                self._should_cache()):
            # Cache the response
            cache_key = self._generate_cache_key()
            response_data = response.get_data(as_text=True)

            # Cache with appropriate timeout
            timeout = self._get_cache_timeout()
            self.cache.set(cache_key, response_data, timeout)

            response.headers['X-Cache'] = 'MISS'

        return response

    def _should_cache(self) -> bool:
        """Determine if request should be cached"""
        # Only cache GET requests
        if request.method != 'GET':
            return False

        # Don't cache admin routes
        if request.path.startswith('/admin'):
            return False

        # Don't cache authenticated requests
        if 'user_id' in request.session:
            return False

        # Don't cache API routes (usually dynamic)
        if request.path.startswith('/api/v1/'):
            return False

        # Cache static assets longer
        if request.path.startswith('/static/'):
            return True

        # Cache only specific routes
        cacheable_paths = [
            '/', '/about', '/projects', '/skills'
        ]

        for path in cacheable_paths:
            if request.path == path or request.path.startswith(path + '/'):
                return True

        return False

    def _generate_cache_key(self) -> str:
        """Generate unique cache key for request"""
        # Include path, query params, and user agent type
        key_data = {
            'path': request.path,
            'query': request.query_string.decode(),
            'device': self._get_device_type(),
            'lang': request.accept_languages.best_match(['en', 'es', 'fr'])
        }

        key_string = json.dumps(key_data, sort_keys=True)
        return f"cache:{hashlib.md5(key_string.encode()).hexdigest()}"

    def _get_cache_timeout(self) -> int:
        """Get cache timeout based on route"""
        if request.path.startswith('/static/'):
            return 86400  # 24 hours

        if request.path in ['/', '/about']:
            return 3600  # 1 hour

        if request.path.startswith('/projects'):
            return 1800  # 30 minutes

        return settings.CACHE.CACHE_DEFAULT_TIMEOUT

    def _get_device_type(self) -> str:
        """Get device type from user agent"""
        user_agent = request.headers.get('User-Agent', '').lower()

        if 'mobile' in user_agent:
            return 'mobile'
        elif 'tablet' in user_agent:
            return 'tablet'
        elif 'bot' in user_agent or 'crawler' in user_agent:
            return 'bot'
        return 'desktop'


def cache_control(timeout: Optional[int] = None, vary: str = None):
    """Decorator for controlling cache behavior"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Apply cache headers
            response = f(*args, **kwargs)

            if timeout is not None:
                response.headers['Cache-Control'] = f'public, max-age={timeout}'
            else:
                response.headers['Cache-Control'] = 'public, max-age=300'

            if vary:
                response.headers['Vary'] = vary

            return response

        return decorated_function

    return decorator


def cache_response(timeout: Optional[int] = None, key_prefix: str = ''):
    """Cache entire response"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            cache = CacheService()

            # Generate cache key
            key_parts = [key_prefix, request.path]
            if request.args:
                key_parts.append(str(sorted(request.args.items())))
            cache_key = f"{':'.join(key_parts)}"
            cache_key = hashlib.md5(cache_key.encode()).hexdigest()

            # Try to get cached response
            cached = cache.get(cache_key)
            if cached:
                response = make_response(cached)
                response.headers['X-Cache'] = 'HIT'
                return response

            # Generate response
            response = f(*args, **kwargs)

            # Cache if successful
            if response.status_code == 200:
                timeout_value = timeout or settings.CACHE.CACHE_DEFAULT_TIMEOUT
                cache.set(cache_key, response.get_data(as_text=True), timeout_value)
                response.headers['X-Cache'] = 'MISS'

            return response

        return decorated_function

    return decorator