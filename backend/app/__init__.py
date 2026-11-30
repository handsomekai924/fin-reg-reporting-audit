from flask import Flask
from flask_cors import CORS

from .extensions import db, migrate


def create_app(config_object="app.config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.json.ensure_ascii = False

    CORS(app)
    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401
    from .api import api_bp

    app.register_blueprint(api_bp, url_prefix="/api/v1")
    return app
