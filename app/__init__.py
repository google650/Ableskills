import os
from flask import Flask
from .database import init_app
from .blueprints.catalog import catalog_bp
from .blueprints.reports import reports_bp
from .blueprints.dashboard import dashboard_bp


def create_app(config_name='default'):
    app = Flask(__name__, instance_relative_config=True)

    from config import config
    app.config.from_object(config[config_name])

    os.makedirs(app.instance_path, exist_ok=True)

    init_app(app)

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(catalog_bp, url_prefix='/catalog')
    app.register_blueprint(reports_bp, url_prefix='/reports')

    return app
