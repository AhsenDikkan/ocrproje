import os
import sqlite3
from flask import g

SCHEMA_FILES = ["sql/01_products.sql", "sql/02_consumption.sql"]

def get_db():
    if "db" not in g:
        path = g.app_config["database"]["sqlite_path"]
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        g.db = sqlite3.connect(path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def init_db(app):
    app.teardown_appcontext(close_db)
    @app.before_request
    def set_config():
        g.app_config = app.config["APP_CONFIG"]
    path = app.config["APP_CONFIG"]["database"]["sqlite_path"]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    for schema in SCHEMA_FILES:
        with open(schema, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
    conn.close()

def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
