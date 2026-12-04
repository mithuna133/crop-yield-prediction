"""Reference data and health endpoints for crops, locations, and service status."""

from __future__ import annotations

import os
from flask import Blueprint, current_app, jsonify, request

from backend.database import db_session
from backend.services.prediction_service import get_ml_metadata
from ml.predict import load_model_bundle

data_bp = Blueprint("data", __name__, url_prefix="/api")


@data_bp.route("/health", methods=["GET"])
def health():
    db_ok = False
    try:
        with db_session() as conn:
            conn.execute("SELECT 1").fetchone()
            db_ok = True
    except Exception:
        db_ok = False

    model_ok = False
    model_name = None
    try:
        model_path = current_app.config["MODEL_PATH"]
        if os.path.exists(model_path):
            load_model_bundle(model_path)
            model_ok = True
            meta = get_ml_metadata()
            model_name = meta.get("best_model")
    except Exception:
        model_ok = False

    status_code = 200 if (db_ok and model_ok) else 503
    return jsonify(
        {
            "status": "ok" if (db_ok and model_ok) else "degraded",
            "database": "connected" if db_ok else "error",
            "model_loaded": model_ok,
            "model_name": model_name,
        }
    ), status_code


@data_bp.route("/crops", methods=["GET"])
def get_crops():
    meta = get_ml_metadata()
    return jsonify(
        {
            "crops": meta.get("crops", []),
            "priority_crops": meta.get("priority_crops", []),
            "seasons": meta.get("seasons", []),
            "seasons_by_crop": meta.get("seasons_by_crop", {}),
            "crop_median_yield": meta.get("crop_median_yield", {}),
            "karnataka_crop_median_yield": meta.get("karnataka_crop_median_yield", {}),
            "supported_features": meta.get("features", []),
            "unsupported_features_note": meta.get("unsupported_features_note", ""),
            "year_range": meta.get("year_range", {"min": 1997, "max": 2014}),
            "default_year": meta.get("default_year", 2014),
        }
    ), 200


@data_bp.route("/locations", methods=["GET"])
def get_locations():
    meta = get_ml_metadata()
    state_filter = request.args.get("state")
    districts_by_state = meta.get("districts_by_state", {})

    if state_filter:
        state_name = state_filter.strip()
        if state_name not in districts_by_state:
            return jsonify({"error": f"Unknown state '{state_name}'."}), 404
        return jsonify(
            {
                "state": state_name,
                "districts": districts_by_state[state_name],
                "rainfall_lookup": meta.get("rainfall_lookup", {}).get(state_name, {}),
                "state_rainfall_lookup": meta.get("state_rainfall_lookup", {}).get(state_name, {}),
            }
        ), 200

    return jsonify(
        {
            "states": meta.get("states", []),
            "districts_by_state": districts_by_state,
            "rainfall_lookup": meta.get("rainfall_lookup", {}),
            "state_rainfall_lookup": meta.get("state_rainfall_lookup", {}),
        }
    ), 200
