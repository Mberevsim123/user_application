from functools import wraps
from typing import Callable, Optional, List
from flask import request, session, flash, redirect, url_for, jsonify, current_app
import jwt
from datetime import datetime, timedelta

from app.core.exceptions import AuthenticationError
from app.config import settings


class AuthMiddleware:
    """Authentication and authorization middleware"""

    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        app.before_request(self.before_request)

    def before_request(self):
        """Process request before hitting route"""
        # Skip authentication for public routes
        if self._is_public_route():
            return

        # Check if authenticated
        if not self.is_authenticated():
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Authentication required'}), 401
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))

    def _is_public_route(self) -> bool:
        """Check if current route is public"""
        public_paths = [
            '/', '/about', '/contact', '/projects', '/skills',
            '/auth/login', '/auth/register', '/auth/forgot-password',
            '/api/v1/public', '/static/', '/health'
        ]

        for path in public_paths:
            if request.path.startswith(path):
                return True

        # Check for admin public routes
        if request.path.startswith('/admin'):
            # Only admin dashboard and login are public
            if request.path in ['/admin/login']:
                return True

        return False

    @staticmethod
    def is_authenticated() -> bool:
        """Check if user is authenticated"""
        return 'user_id' in session

    @staticmethod
    def generate_jwt(user_id: int, user_data: dict) -> str:
        """Generate JWT token"""
        payload = {
            'user_id': user_id,
            **user_data,
            'exp': datetime.utcnow() + timedelta(
                seconds=settings.SECURITY.JWT_ACCESS_TOKEN_EXPIRES
            ),
            'iat': datetime.utcnow()
        }
        return jwt.encode(
            payload,
            settings.SECURITY.JWT_SECRET_KEY,
            algorithm='HS256'
        )

    @staticmethod
    def decode_jwt(token: str) -> dict:
        """Decode JWT token"""
        try:
            payload = jwt.decode(
                token,
                settings.SECURITY.JWT_SECRET_KEY,
                algorithms=['HS256']
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid token")


def authenticate(required: bool = True):
    """Decorator to require authentication"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if required and not AuthMiddleware.is_authenticated():
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Authentication required'}), 401
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            return f(*args, **kwargs)

        return decorated_function

    return decorator


def authorize(roles: Optional[List[str]] = None, admin_required: bool = False):
    """Decorator for role-based authorization"""

    def decorator(f: Callable):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if admin_required and not session.get('is_admin', False):
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Admin privileges required'}), 403
                flash('Admin privileges required.', 'danger')
                return redirect(url_for('main.index'))

            if roles and session.get('role') not in roles:
                if request.path.startswith('/api/'):
                    return jsonify({'error': 'Insufficient permissions'}), 403
                flash('Insufficient permissions.', 'danger')
                return redirect(url_for('main.index'))

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def jwt_required(f: Callable):
    """Decorator to require JWT authentication for API routes"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid authorization header'}), 401

        token = auth_header.split(' ')[1]
        try:
            payload = AuthMiddleware.decode_jwt(token)
            request.user_id = payload.get('user_id')
            request.user_data = payload
        except AuthenticationError as e:
            return jsonify({'error': str(e)}), 401

        return f(*args, **kwargs)

    return decorated_function


def session_required(f: Callable):
    """Decorator to ensure session is valid"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not AuthMiddleware.is_authenticated():
            return redirect(url_for('auth.login'))

        # Check if session is expired
        last_activity = session.get('last_activity')
        if last_activity:
            from datetime import datetime
            last_activity = datetime.fromisoformat(last_activity)
            if (datetime.utcnow() - last_activity) > timedelta(hours=8):
                session.clear()
                flash('Session expired. Please log in again.', 'warning')
                return redirect(url_for('auth.login'))

        # Update last activity
        session['last_activity'] = datetime.utcnow().isoformat()

        return f(*args, **kwargs)

    return decorated_function