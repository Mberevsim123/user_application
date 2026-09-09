from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import hashlib
import secrets

from flask import session, request, current_app

from app.core.exceptions import AuthenticationError
from app.config import settings


class SessionManager:
    """Advanced session management"""

    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize session manager with app"""
        app.config['SESSION_COOKIE_NAME'] = 'portfolio_session'
        app.config['SESSION_COOKIE_SECURE'] = settings.SECURITY.SESSION_COOKIE_SECURE
        app.config['SESSION_COOKIE_HTTPONLY'] = settings.SECURITY.SESSION_COOKIE_HTTPONLY
        app.config['SESSION_COOKIE_SAMESITE'] = settings.SECURITY.SESSION_COOKIE_SAMESITE
        app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

        self._setup_session_handlers(app)

    def _setup_session_handlers(self, app):
        """Setup session event handlers"""

        @app.before_request
        def before_request():
            """Validate session before each request"""
            if 'user_id' in session:
                self._validate_session()
                session['last_activity'] = datetime.utcnow().isoformat()

        @app.after_request
        def after_request(response):
            """Clean up session after request"""
            if 'user_id' in session:
                last_activity = session.get('last_activity')
                if last_activity:
                    last_activity = datetime.fromisoformat(last_activity)
                    if (datetime.utcnow() - last_activity) > timedelta(hours=8):
                        self.logout()

            return response

    def _validate_session(self):
        """Validate current session"""
        user_agent = request.headers.get('User-Agent', '')
        ip_address = request.remote_addr

        stored_user_agent = session.get('user_agent')
        stored_ip = session.get('ip_address')

        if stored_user_agent and stored_user_agent != user_agent:
            self.clear_session()
            raise AuthenticationError("Session validation failed")

    def create_session(self, user_id: int, user_data: Dict[str, Any] = None):
        """Create a new session for user"""
        session.clear()
        session['user_id'] = user_id
        session['created_at'] = datetime.utcnow().isoformat()
        session['last_activity'] = datetime.utcnow().isoformat()
        session['user_agent'] = request.headers.get('User-Agent', '')
        session['ip_address'] = request.remote_addr
        session['session_id'] = self._generate_session_id()

        if user_data:
            session['user_data'] = user_data

        session.permanent = True

    def logout(self):
        """Logout user and clear session"""
        session.clear()

    def clear_session(self):
        """Clear all session data"""
        session.clear()

    def _generate_session_id(self) -> str:
        """Generate unique session ID"""
        token = secrets.token_urlsafe(32)
        return hashlib.sha256(token.encode()).hexdigest()

    def get_user_id(self) -> Optional[int]:
        """Get current user ID from session"""
        return session.get('user_id')

    def set_user_data(self, key: str, value: Any):
        """Set user-specific data in session"""
        if 'user_data' not in session:
            session['user_data'] = {}

        if not isinstance(session['user_data'], dict):
            session['user_data'] = {}

        session['user_data'][key] = value

    def get_user_data(self, key: str, default: Any = None) -> Any:
        """Get user-specific data from session"""
        user_data = session.get('user_data', {})
        return user_data.get(key, default)

    def is_authenticated(self) -> bool:
        """Check if user is authenticated"""
        return 'user_id' in session

    def get_session_info(self) -> Dict[str, Any]:
        """Get session information"""
        return {
            'user_id': self.get_user_id(),
            'created_at': session.get('created_at'),
            'last_activity': session.get('last_activity'),
            'is_authenticated': self.is_authenticated()
        }


class SessionStore:
    """Alternative session storage (for distributed environments)"""

    def __init__(self, cache_service=None):
        self.cache = cache_service

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data from cache"""
        if self.cache:
            import json
            data = self.cache.get(f"session:{session_id}")
            if data:
                return json.loads(data)
        return None

    def set_session(self, session_id: str, data: Dict[str, Any],
                    expires: int = 3600):
        """Store session data in cache"""
        if self.cache:
            import json
            self.cache.set(f"session:{session_id}", json.dumps(data), expires)

    def delete_session(self, session_id: str):
        """Delete session from cache"""
        if self.cache:
            self.cache.delete(f"session:{session_id}")


session_manager = SessionManager()

__all__ = ['session_manager', 'SessionManager', 'SessionStore']