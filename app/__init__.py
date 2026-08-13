import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)

    # Base config
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "thagent-dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
        base_dir, "thagent.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Initialize DB
    db.init_app(app)

    # Register blueprints
    from app.routes import register_blueprints

    register_blueprints(app)

    # Create tables
    with app.app_context():
        from app import models  # noqa: F401

        db.create_all()
        _init_default_settings()

    return app


def _init_default_settings():
    """Initialize default settings in DB if empty."""
    from app.models import Setting

    defaults = {
        "splunk_url": "",
        "splunk_token": "",
        "splunk_default_index": "main",
        "splunk_verify_ssl": "false",
        "ai_api_key": "",
        "ai_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "ai_model": "qwen3.7-max",
        "default_time_range": "7d",
        "max_results": "1000",
        "max_search_seconds": "86400",
        "spl_blacklist": "delete,outputlookup,collect,map,sendemail,scrub,archive",
    }
    for key, value in defaults.items():
        if not Setting.query.filter_by(key=key).first():
            db.session.add(Setting(key=key, value=value))
    db.session.commit()
