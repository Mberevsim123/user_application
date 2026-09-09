from flask import Blueprint, render_template, request, redirect, url_for, session
from app.database.db import db
from app.services.admin_service import AdminService
from app.utils.decorators import login_required
from app.utils.helpers import SessionHelper

auth_bp = Blueprint('auth', __name__, url_prefix='/auth', template_folder='../templates')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('user_id'):
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = AdminService.authenticate(db.session, username, password)
        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            SessionHelper.flash_success('Logged in successfully')
            return redirect(url_for('admin.dashboard'))
        else:
            SessionHelper.flash_error('Invalid credentials')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    SessionHelper.flash_success('Logged out successfully')
    return redirect(url_for('auth.login'))


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if new_password != confirm_password:
            SessionHelper.flash_error('Passwords do not match')
            return render_template('auth/change_password.html')

        try:
            AdminService.change_password(db.session, session['user_id'], current_password, new_password)
            SessionHelper.flash_success('Password changed successfully')
            return redirect(url_for('admin.dashboard'))
        except Exception as e:
            SessionHelper.flash_error(str(e))

    return render_template('auth/change_password.html')