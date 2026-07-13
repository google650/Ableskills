import os
from flask import Flask, session, request, redirect, url_for
from .database import init_app
from .blueprints.auth import auth_bp
from .blueprints.dashboard import dashboard_bp
from .blueprints.properties import properties_bp
from .blueprints.guests import guests_bp
from .blueprints.bookings import bookings_bp


def create_app(config_name='default'):
    app = Flask(__name__, instance_relative_config=True)

    from config import config
    app.config.from_object(config[config_name])

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)

    init_app(app)

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(properties_bp, url_prefix='/properties')
    app.register_blueprint(guests_bp, url_prefix='/guests')
    app.register_blueprint(bookings_bp, url_prefix='/bookings')

    @app.before_request
    def require_login():
        if request.endpoint in (None, 'static') or request.endpoint.startswith('auth.'):
            return
        if not session.get('authenticated'):
            return redirect(url_for('auth.login', next=request.path))

    return app
