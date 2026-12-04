"""Flask REST API entrypoint for Crop Yield Prediction."""

from __future__ import annotations

import os
import sys
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template
from flask_cors import CORS

# Ensure project root is importable even when running `python app.py` from backend/
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.config import Config
from backend.database import init_db
from backend.routes.auth_routes import auth_bp
from backend.routes.data_routes import data_bp
from backend.routes.prediction_routes import prediction_bp


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Application factory creating and configuring the Flask instance."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    cors_origins = app.config.get("CORS_ORIGINS", "*")
    origins_list = (
        "*"
        if cors_origins.strip() == "*"
        else [o.strip() for o in cors_origins.split(",") if o.strip()]
    )
    CORS(app, resources={r"/api/*": {"origins": origins_list}})

    # Train model automatically if missing when running in normal mode
    model_path = app.config["MODEL_PATH"]
    if not os.path.exists(model_path) and not app.config.get("TESTING", False):
        from ml.train_model import train_and_save

        train_and_save()

    db_dir = os.path.dirname(os.path.abspath(app.config["DATABASE_PATH"]))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    init_db(app.config["DATABASE_PATH"])

    app.register_blueprint(auth_bp)
    app.register_blueprint(data_bp)
    app.register_blueprint(prediction_bp)

    @app.route("/", methods=["GET"])
    def index():
        return render_template("index.html")

    @app.route("/api", methods=["GET"])
    def api_directory():
        return jsonify(
            {
                "service": "Crop Yield Prediction API",
                "health": "/api/health",
                "endpoints": [
                    "POST /api/register",
                    "POST /api/login",
                    "GET /api/profile",
                    "GET /api/crops",
                    "GET /api/locations",
                    "POST /api/predict",
                    "GET /api/history",
                    "GET /api/history/<id>",
                    "DELETE /api/history/<id>",
                    "GET /api/health",
                ],
            }
        ), 200

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(_err):
        return jsonify({"error": "HTTP method not allowed."}), 405

    @app.errorhandler(500)
    def internal_error(_err):
        return jsonify({"error": "Internal server error."}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
