import os
from flask import Flask
from app.config import load_config
from app.db import init_db

def create_app(test_config=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    if test_config is not None:
        config = test_config
    else:
        config = load_config(os.getenv("CONFIG_PATH", "config.json"))
    app.secret_key = config["app"]["secret_key"]
    app.config["APP_CONFIG"] = config
    init_db(app)
    from app.routes.pages import bp as pages_bp
    from app.routes.api import bp as api_bp
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    return app
