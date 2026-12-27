import sqlite3
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .config import Config, load_secret_key
from .extensions import csrf, db, login_manager
from .services.clock import in_india


@event.listens_for(Engine, "connect")
def set_up_connection(connection, _record):
    if isinstance(connection, sqlite3.Connection):
        # SQLite ignores foreign keys unless each connection turns them on.
        connection.execute("PRAGMA foreign_keys=ON")
    else:
        # Online Postgres shares connections, which can break prepared statements.
        connection.prepare_threshold = None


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

    register_login(app)
    register_routes(app)
    register_errors(app)
    register_filters(app)

    from .services.setup import init_database

    with app.app_context():
        init_database()

    return app


def is_api_request():
    return request.path.startswith("/api/")


def register_login(app):
    from .models import User

    @login_manager.unauthorized_handler
    def ask_to_log_in():
        if is_api_request():
            return jsonify(error="Log in first."), 401
        flash("Log in to continue.", "info")
        return redirect(url_for("auth.login"))

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))


def register_routes(app):
    from .routes import admin, api, auth, user

    for module in (auth, admin, user, api):
        app.register_blueprint(module.bp)


def register_errors(app):
    def page(code, title, message):
        if is_api_request():
            return jsonify(error=message), code
        return render_template("error.html", title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(error):
        return page(400, "Bad request", error.description)

    @app.errorhandler(403)
    def forbidden(_error):
        return page(403, "Not allowed", "Your account can't open this page.")

    @app.errorhandler(404)
    def not_found(_error):
        return page(404, "Page not found", "This page doesn't exist or was removed.")

    @app.errorhandler(CSRFError)
    def expired_form(_error):
        return page(400, "Form expired", "Go back, reload the page and try again.")


def register_filters(app):
    @app.template_filter("local_time")
    def local_time(value):
        """Show a stored UTC time in Indian time."""
        if value is None:
            return "–"
        return in_india(value).strftime("%d %b %Y, %I:%M %p")

    @app.template_filter("rupees")
    def rupees(value):
        return "–" if value is None else f"₹{value:,}"

    @app.template_filter("initials")
    def initials(name):
        """First letters of the first and last names, for the round avatars."""
        words = name.split()
        return "".join(word[0] for word in (words[:1] + words[1:][-1:])).upper()
