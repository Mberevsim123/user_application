from functools import wraps
from flask import session, flash, redirect, url_for, request, jsonify, current_app
from typing import Optional, Callable
from app.utils.helpers import get_client_ip
from app.core.exceptions import RateLimitExceeded


def login_required(f: Callable) -> Callable:
    """Decorator to require login"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)

    return decorated_function


def admin_required(f: Callable) -> Callable:
    """Decorator to require admin privileges"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))

        from app.models.user_model import User
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Admin privileges required.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)

    return decorated_function


def rate_limit(max_requests: int = 100, window: int = 3600):
    """Rate limiting decorator"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Simple in-memory rate limiting
            if not hasattr(current_app, '_rate_limits'):
                current_app._rate_limits = {}

            client_ip = get_client_ip()
            key = f"rate_limit:{client_ip}:{f.__name__}"

            cache = current_app._rate_limits
            count = cache.get(key, 0)

            if count >= max_requests:
                raise RateLimitExceeded(f"Rate limit exceeded. Max {max_requests} requests per {window // 60} minutes.")

            cache[key] = count + 1
            # Clean up old entries
            if len(cache) > 1000:
                # Simple cleanup - remove oldest entries
                keys_to_remove = list(cache.keys())[:100]
                for k in keys_to_remove:
                    cache.pop(k, None)

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def cache_response(timeout: Optional[int] = 300):
    """Cache response decorator"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Only cache GET requests
            if request.method != 'GET':
                return f(*args, **kwargs)

            # Simple in-memory cache
            if not hasattr(current_app, '_response_cache'):
                current_app._response_cache = {}

            import hashlib
            import json

            cache_key = f"response:{request.path}:{hashlib.md5(str(sorted(request.args.items())).encode()).hexdigest()}"

            cache = current_app._response_cache
            cached = cache.get(cache_key)

            if cached:
                from flask import make_response
                response = make_response(cached['content'])
                response.headers['X-Cache'] = 'HIT'
                return response

            response = f(*args, **kwargs)

            # Only cache successful responses
            if response.status_code == 200:
                cache[cache_key] = {
                    'content': response.get_data(as_text=True),
                    'timeout': timeout or 300,
                    'timestamp': __import__('time').time()
                }
                response.headers['X-Cache'] = 'MISS'

            return response

        return decorated_function

    return decorator


def validate_json(f: Callable) -> Callable:
    """Validate JSON request decorator"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            return jsonify({'error': 'Content-Type must be application/json'}), 400
        return f(*args, **kwargs)

    return decorated_function


def log_execution(f: Callable) -> Callable:
    """Log function execution time"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        import time
        start = time.time()
        result = f(*args, **kwargs)
        duration = time.time() - start

        if duration > 1.0:
            import logging
            logging.warning(f"Slow operation: {f.__name__} took {duration:.2f}s")

        return result

    return decorated_function


def handle_exceptions(f: Callable) -> Callable:
    """Global exception handler decorator"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            import logging
            logging.error(f"Error in {f.__name__}: {str(e)}", exc_info=True)

            if request.path.startswith('/api/'):
                return jsonify({
                    'error': 'An internal error occurred',
                    'message': str(e) if current_app.debug else None
                }), 500

            flash('An unexpected error occurred.', 'error')
            return redirect(url_for('main.index'))

    return decorated_function


def csrf_protect(f: Callable) -> Callable:
    """CSRF protection decorator"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method in ['POST', 'PUT', 'DELETE', 'PATCH']:
            token = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
            session_token = session.get('csrf_token')

            if not token or not session_token or token != session_token:
                flash('CSRF token validation failed.', 'error')
                return redirect(url_for('main.index'))

        return f(*args, **kwargs)

    return decorated_function


def request_limiter(f: Callable) -> Callable:
    """Limit request size"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import request

        # Limit request size to 1MB for non-file uploads
        if request.content_length and request.content_length > 1 * 1024 * 1024:
            return jsonify({'error': 'Request too large'}), 413

        return f(*args, **kwargs)

    return decorated_function