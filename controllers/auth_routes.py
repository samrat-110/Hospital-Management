from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from models.models import db, User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            # redirect to role-specific dashboards later; for now go home
            return render_template('index.html', message='Logged in'), 200
        return render_template('login.html', error='Invalid username/password'), 200
    return render_template('login.html'), 200

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return render_template('index.html', message='Logged out'), 200

# Optional: simple patient registration route
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if not username or not password:
            return render_template('register.html', error='Username and password required'), 200
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists'), 200
        user = User(username=username, role='patient')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return render_template('login.html', message='Account created. Please login'), 200
    return render_template('register.html'), 200
