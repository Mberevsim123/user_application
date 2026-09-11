# ============================================================================
# STANDARD LIBRARY IMPORTS
# ============================================================================
import os
import sys
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Optional

# ============================================================================
# FLASK IMPORTS
# ============================================================================
from flask import Flask, render_template, request, g, session, flash
from flask_cors import CORS
from flask_migrate import Migrate
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

# ============================================================================
# APPLICATION IMPORTS - All from 'app' directory
# ============================================================================
from app.config import settings
from app.database.db import db, db_manager
from app.core.exceptions import BaseAppException, handle_exception
from app.utils.helpers import get_client_ip, get_user_agent
from app.utils.upload import ensure_upload_directories
from app.utils.seo import seo_manager


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

def setup_logging(app: Flask) -> None:
    """Configure application logging"""
    log_level = getattr(logging, settings.LOGGING.LOG_LEVEL.upper(), logging.INFO)

    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(settings.LOGGING.LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove existing handlers to avoid duplication
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    formatter = logging.Formatter(
        settings.LOGGING.LOG_FORMAT,
        settings.LOGGING.LOG_DATE_FORMAT
    )

    # Console logging is always enabled so Render can collect app logs.
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    if settings.LOGGING.LOG_FILE:
        file_handler = RotatingFileHandler(
            settings.LOGGING.LOG_FILE,
            maxBytes=settings.LOGGING.LOG_MAX_BYTES,
            backupCount=settings.LOGGING.LOG_BACKUP_COUNT
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Set SQLAlchemy logging
    if settings.DATABASE.DATABASE_ECHO:
        logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)

    app.logger.info(f"Logging initialized at {settings.LOGGING.LOG_FILE}")


# ============================================================================
# EXTENSION INITIALIZATION
# ============================================================================

# Initialize extensions
csrf = CSRFProtect()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.RATELIMIT.RATELIMIT_DEFAULT],
    storage_uri=settings.RATELIMIT.RATELIMIT_STORAGE_URL,
    strategy=settings.RATELIMIT.RATELIMIT_STRATEGY,
    headers_enabled=settings.RATELIMIT.RATELIMIT_HEADERS_ENABLED,
    swallow_errors=settings.RATELIMIT.RATELIMIT_SWALLOW_ERRORS
)
talisman = Talisman()


# ============================================================================
# APPLICATION FACTORY
# ============================================================================

def create_app(config_object=None) -> Flask:
    """
    Application factory function.
    Creates and configures the Flask application instance.
    """
    # Create Flask app
    app = Flask(
        __name__,
        template_folder='templates',
        static_folder='static'
    )

    # Load configuration
    if config_object:
        app.config.from_object(config_object)
    else:
        app.config.from_object(settings)

    # Set additional config
    app.config['SECRET_KEY'] = settings.SECURITY.SECRET_KEY
    app.config['WTF_CSRF_ENABLED'] = settings.SECURITY.CSRF_ENABLED
    app.config['WTF_CSRF_TIME_LIMIT'] = settings.SECURITY.CSRF_TIME_LIMIT
    app.config['MAX_CONTENT_LENGTH'] = settings.UPLOAD.MAX_CONTENT_LENGTH
    app.config['MEDIA_URL'] = settings.UPLOAD.MEDIA_URL

    # Proxy fix for reverse proxy setups
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Initialize extensions
    initialize_extensions(app)

    # Ensure media storage exists before serving requests.
    ensure_upload_directories()

    # Register blueprints
    register_blueprints(app)

    # Register error handlers
    register_error_handlers(app)

    # Setup logging
    setup_logging(app)

    # Add context processors
    add_context_processors(app)

    # Add before/after request handlers
    register_request_handlers(app)

    app.logger.info(f"Application '{settings.APP_NAME}' v{settings.APP_VERSION} initialized")
    app.logger.info(f"Environment: {settings.ENVIRONMENT}")
    app.logger.info(f"Debug mode: {settings.DEBUG}")

    return app


def initialize_extensions(app: Flask) -> None:
    """Initialize all Flask extensions"""
    # Database
    db_manager.init_app(app)

    # Migrations
    Migrate(app, db, directory='app/migrations')

    cors_origins = settings.CORS_ORIGINS
    if not cors_origins:
        cors_origins = [str(settings.SEO.SITE_URL)] if settings.ENVIRONMENT == "production" else "*"

    # CORS
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": cors_origins,
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"]
            }
        }
    )

    # CSRF Protection
    csrf.init_app(app)

    # Rate Limiting
    limiter.init_app(app)

    # Security Headers (Talisman)
    csp_enabled = getattr(settings, 'CSP_ENABLED', False)

    talisman.init_app(
        app,
        content_security_policy={
            'default-src': "'self'",
            'script-src': [
                "'self'",
                "'unsafe-inline'",
                "https://cdnjs.cloudflare.com",
                "https://cdn.jsdelivr.net",
                "https://code.jquery.com"
            ],
            'style-src': [
                "'self'",
                "'unsafe-inline'",
                "https://fonts.googleapis.com",
                "https://cdnjs.cloudflare.com"
            ],
            'font-src': [
                "'self'",
                "https://fonts.gstatic.com",
                "https://cdnjs.cloudflare.com"
            ],
            'img-src': [
                "'self'",
                "data:",
                "https://*",
                "http://*"
            ],
            'connect-src': ["'self'"],
            'frame-src': ["'none'"],
            'object-src': ["'none'"],
            'base-uri': ["'self'"]
        } if csp_enabled else None,
        force_https=settings.SECURITY.SESSION_COOKIE_SECURE,
        force_https_permanent=True,
        frame_options='DENY',
        frame_options_allow_from=None,
        content_security_policy_report_only=False,
        content_security_policy_nonce_in=['script-src'],
        force_file_save=False
    )


def register_blueprints(app: Flask) -> None:
    """Register all application blueprints"""
    # Import blueprints from app directory
    from app.routes import app_bp
    from app.admin import admin_bp
    from app.auth.user_profile import auth_bp
    from app.api.v1.routes import api_bp

    # Register with URL prefixes
    app.register_blueprint(app_bp, url_prefix='')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(api_bp, url_prefix='/api/v1')

    app.logger.info("Blueprints registered successfully")


def register_error_handlers(app: Flask) -> None:
    """Register custom error handlers"""

    @app.errorhandler(400)
    def bad_request(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 400
        return render_template('errors/400.html'), 400

    @app.errorhandler(403)
    def forbidden(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 403
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 404
        return render_template('errors/404.html'), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 405
        return render_template('errors/405.html'), 405

    @app.errorhandler(413)
    def request_entity_too_large(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 413
        flash('File too large. Maximum size is 16MB.', 'error')
        return render_template('errors/413.html'), 413

    @app.errorhandler(429)
    def ratelimit_handler(error):
        if request.path.startswith('/api/'):
            return handle_exception(error), 429
        return render_template('errors/429.html'), 429

    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(f"Internal Server Error: {error}")
        if request.path.startswith('/api/'):
            return handle_exception(error), 500
        return render_template('errors/500.html'), 500

    @app.errorhandler(BaseAppException)
    def handle_app_exception(error):
        app.logger.warning(f"Application Exception: {error.message}")
        if request.path.startswith('/api/'):
            return handle_exception(error), error.status_code
        flash(error.message, 'error')
        return render_template('errors/error.html', error=error), error.status_code

    @app.errorhandler(Exception)
    def handle_unhandled_exception(error):
        app.logger.error(f"Unhandled Exception: {error}", exc_info=True)
        if request.path.startswith('/api/'):
            return handle_exception(error), 500
        return render_template('errors/500.html'), 500

    app.logger.info("Error handlers registered successfully")


def add_context_processors(app: Flask) -> None:
    """Add context processors for templates"""

    @app.context_processor
    def utility_processor():
        """Make utility functions available to templates"""
        return {
            'now': datetime.utcnow,
            'current_year': datetime.utcnow().year,
            'site_name': settings.SEO.SITE_NAME,
            'site_description': settings.SEO.SITE_DESCRIPTION,
            'site_url': str(settings.SEO.SITE_URL),
            'debug': app.debug,
            'app_version': settings.APP_VERSION,
            'environment': settings.ENVIRONMENT
        }

    @app.context_processor
    def seo_processor():
        """Make SEO data available to templates"""
        endpoint = request.endpoint.split('.')[-1] if request.endpoint else 'home'
        meta = seo_manager.get_meta_for_page(endpoint)
        return {'seo': meta}

    @app.context_processor
    def session_processor():
        """Make session data available to templates"""
        return {
            'is_authenticated': 'user_id' in session,
            'admin_user': session.get('username'),
            'is_admin': session.get('is_admin', False)
        }

    app.logger.info("Context processors registered successfully")


def register_request_handlers(app: Flask) -> None:
    """Register before_request and after_request handlers"""

    @app.before_request
    def before_request():
        """Execute before each request"""
        g.start_time = datetime.utcnow()
        g.client_ip = get_client_ip()
        g.user_agent = get_user_agent()

        if request.path.startswith('/admin') or request.path.startswith('/api'):
            g.skip_cache = True
        else:
            g.skip_cache = False

    @app.after_request
    def after_request(response):
        """Execute after each request"""
        if hasattr(g, 'start_time'):
            duration = (datetime.utcnow() - g.start_time).total_seconds() * 1000
            if duration > 1000:
                app.logger.warning(
                    f"Slow request: {request.method} {request.path} "
                    f"took {duration:.2f}ms from {g.get('client_ip', 'unknown')}"
                )

        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'

        return response

    @app.teardown_request
    def teardown_request(exception=None):
        if exception:
            app.logger.error(f"Request teardown error: {exception}")

        try:
            db.session.remove()
        except Exception as e:
            app.logger.error(f"Database session teardown error: {e}")

    app.logger.info("Request handlers registered successfully")


# ============================================================================
# SHELL CONTEXT (for Flask shell)
# ============================================================================

def make_shell_context():
    """Create shell context for Flask CLI"""
    from app.models import (
        User, Profile, Skill, Tag, Project, ProjectImage,
        Experience, Education, Certification, ContactMessage, SiteSetting
    )
    from app.services import (
        ProfileService, ProjectService, SkillService, TagService,
        ExperienceService, EducationService, CertificationService,
        ContactService, SettingService, AdminService
    )

    return {
        'db': db,
        'app': app,
        'User': User,
        'Profile': Profile,
        'Skill': Skill,
        'Tag': Tag,
        'Project': Project,
        'ProjectImage': ProjectImage,
        'Experience': Experience,
        'Education': Education,
        'Certification': Certification,
        'ContactMessage': ContactMessage,
        'SiteSetting': SiteSetting,
        'ProfileService': ProfileService,
        'ProjectService': ProjectService,
        'SkillService': SkillService,
        'TagService': TagService,
        'ExperienceService': ExperienceService,
        'EducationService': EducationService,
        'CertificationService': CertificationService,
        'ContactService': ContactService,
        'SettingService': SettingService,
        'AdminService': AdminService
    }


# ============================================================================
# CREATE APPLICATION INSTANCE
# ============================================================================

app = create_app()
app.shell_context_processor(make_shell_context)


# ============================================================================
# CLI COMMANDS
# ============================================================================

@app.cli.command('create-admin')
def create_admin_command():
    """Create an admin user from CLI"""
    import click
    from app.services.admin_service import AdminService

    username = click.prompt('Username')
    email = click.prompt('Email')
    password = click.prompt('Password', hide_input=True, confirmation_prompt=True)

    try:
        with db_manager.session_scope() as session:
            user = AdminService.create_admin(session, username, email, password)
            click.echo(click.style(f'✓ Admin user "{username}" created successfully!', fg='green'))
    except Exception as e:
        click.echo(click.style(f'✗ Error: {str(e)}', fg='red'))


@app.cli.command('db-status')
def db_status_command():
    """Check database connection status"""
    import click
    from sqlalchemy import text

    try:
        with db_manager.session_scope() as session:
            result = session.execute(text('SELECT 1')).scalar()
            if result == 1:
                click.echo(click.style('✓ Database connection successful', fg='green'))
                pool_status = db_manager.get_pool_status()
                if pool_status:
                    click.echo(f"  Pool size: {pool_status.get('size', 'N/A')}")
                    click.echo(f"  Active connections: {pool_status.get('checked_in', 'N/A')}")
        click.echo(f"  Database URL: {settings.DATABASE.DATABASE_URL.split('@')[0].split('://')[0]}://***@***")
    except Exception as e:
        click.echo(click.style(f'✗ Database connection failed: {str(e)}', fg='red'))


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=settings.DEBUG,
        threaded=True
    )
