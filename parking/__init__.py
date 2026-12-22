from pathlib import Path

from flask import Flask
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .config import Config, load_secret_key
from .extensions import csrf, db, login_manager


@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, _record):
    """SQLite ignores foreign keys unless each connection turns them on."""
    connection.execute("PRAGMA foreign_keys=ON")


def create_app(test_config=None):
    app = Flask(__name__, instance_path=str(Path(__file__).parent.parent / "instance"))
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        Path(app.instance_path).mkdir(exist_ok=True)
        app.config["SECRET_KEY"] = load_secret_key(app.instance_path)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .services.setup import init_database

    with app.app_context():
        init_database()

    return app
