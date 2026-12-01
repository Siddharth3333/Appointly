
from flask import Flask
from flask_cors import CORS

from app.config import Config
from app.extensions import db, migrate


def create_app(config_class=Config):
    app = Flask(__name__)

    app.config.from_object(config_class)

    CORS(
    app,
    supports_credentials=True,
    origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://appointly-frontend-k3vi.onrender.com"
    ]
)

    db.init_app(app)
    migrate.init_app(app, db)
    from app import models

    @app.get("/")
    def home():
        return {
            "message": "Appointly API is running",
            "status": "success"
        }, 200

    @app.get("/api/health")
    def health():
        return {
            "status": "healthy",
            "service": "Appointly API"
        }, 200

    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from app.routes.services import services_bp
    app.register_blueprint(services_bp)

    from app.routes.availability import availability_bp
    app.register_blueprint(availability_bp)

    from app.routes.blocked_time import blocked_time_bp
    app.register_blueprint(blocked_time_bp)

    from app.routes.clients import clients_bp
    app.register_blueprint(clients_bp)

    from app.routes.appointments import appointments_bp
    app.register_blueprint(appointments_bp)

    from app.routes.reminders import reminders_bp
    app.register_blueprint(reminders_bp)

    from app.routes.public import public_bp
    app.register_blueprint(public_bp)

    return app
