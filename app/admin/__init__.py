from flask import Blueprint, session, current_app, request, redirect, url_for
from flask import render_template
from app.services.contact_service import ContactService
from app.database.db import db
from app.utils.helpers import SessionHelper

# Create the admin blueprint
admin_bp = Blueprint(
    'admin',
    __name__,
    url_prefix='/admin',
    template_folder='../templates'
)


# ============================================================================
# CONTEXT PROCESSOR - Makes admin data available to all templates
# ============================================================================

@admin_bp.context_processor
def admin_context_processor():
    """Make admin data available to all admin templates"""
    def get_unread_count():
        try:
            return ContactService.get_unread_count(db.session)
        except:
            return 0
    
    return {
        'admin_user': session.get('username'),
        'is_admin': session.get('is_admin', False),
        'unread_messages': get_unread_count(),
        'admin_version': '1.0.0'
    }


# ============================================================================
# BEFORE REQUEST HANDLER - Session validation and maintenance
# ============================================================================

@admin_bp.before_request
def before_request():
    """Validate admin session before each request"""
    # Skip validation for public admin auth pages
    if request.endpoint in ('admin.login', 'admin.register'):
        return
    
    # Check if user is authenticated for admin routes
    if request.endpoint and request.endpoint.startswith('admin.'):
        if 'user_id' not in session:
            SessionHelper.flash_error('Please log in to access the admin panel')
            return redirect(url_for('admin.login'))
        
        # Verify user still exists and is admin
        from app.models.user_model import User
        user = User.query.get(session.get('user_id'))
        if not user or not user.is_admin:
            session.clear()
            SessionHelper.flash_error('Access denied. Admin privileges required.')
            return redirect(url_for('admin.login'))


# ============================================================================
# AFTER REQUEST HANDLER
# ============================================================================

@admin_bp.after_request
def after_request(response):
    """Add security headers to admin responses"""
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


# ============================================================================
# ERROR HANDLER - Admin specific error handling
# ============================================================================

@admin_bp.errorhandler(404)
def admin_not_found(error):
    """Custom 404 for admin area"""
    return render_template('admin/404.html'), 404

@admin_bp.errorhandler(403)
def admin_forbidden(error):
    """Custom 403 for admin area"""
    SessionHelper.flash_error('You do not have permission to access this page')
    return redirect(url_for('admin.dashboard'))

@admin_bp.errorhandler(500)
def admin_server_error(error):
    """Custom 500 for admin area"""
    current_app.logger.error(f"Admin server error: {str(error)}")
    return render_template('admin/500.html'), 500


# ============================================================================
# REGISTER BLUEPRINT ROUTES
# ============================================================================

# Import routes after blueprint definition to avoid circular imports
from . import admin_routes


# ============================================================================
# BLUEPRINT TEARDOWN
# ============================================================================

@admin_bp.teardown_request
def teardown_request(exception=None):
    """Close database session after request"""
    if exception:
        current_app.logger.error(f"Admin request error: {exception}")
    
    try:
        db.session.remove()
    except:
        pass


__all__ = ['admin_bp']
