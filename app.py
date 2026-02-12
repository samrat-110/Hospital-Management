from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from models.models import db, init_db, seed_data, User
from controllers.admin_routes import admin_bp
from controllers.user_routes import user_bp
from controllers.auth_routes import auth_bp
from controllers.appointment_routes import appointments_bp

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config['SECRET_KEY'] = 'change-this-secret-for-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mad1.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    # Flask-Login
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.context_processor
    def inject_user():
        return dict(current_user=current_user)

    # Register blueprints
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(appointments_bp)

    @app.route('/')
    def index():
        return render_template('index.html'), 200

    with app.app_context():
        init_db()
        seed_data()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
