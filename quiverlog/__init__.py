import os

from flask import Flask
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from quiverlog.config import get_config
from quiverlog.extensions import db, login_manager

csrf = CSRFProtect()


def create_app(config_class=None):
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    app.config.setdefault(
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///" + os.path.join(app.instance_path, "quiverlog.sqlite"),
    )

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from quiverlog.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from quiverlog.routes.auth import bp as auth_bp
    from quiverlog.routes.sessions import bp as sessions_bp
    from quiverlog.routes.passes import bp as passes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(passes_bp)

    from quiverlog import models  # noqa: F401

    with app.app_context():
        db.create_all()
        from quiverlog.schema_migrate import ensure_sqlite_schema

        ensure_sqlite_schema(db)

    if os.environ.get("FLASK_ENV") == "production":
        app.wsgi_app = ProxyFix(
            app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1, x_prefix=1
        )

    return app
