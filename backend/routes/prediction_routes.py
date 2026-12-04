"""Prediction and prediction history API routes."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from backend.auth import require_auth
from backend.database import (
    delete_prediction_by_id,
    get_prediction_by_id,
    list_predictions_for_user,
)
from backend.models.schemas import validate_prediction_payload
from backend.services.prediction_service import (
    get_ml_metadata,
    run_and_store_prediction,
)

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api")


@prediction_bp.route("/predict", methods=["POST"])
@require_auth
def predict():
    payload = request.get_json(silent=True)
    metadata = get_ml_metadata()
    cleaned, err = validate_prediction_payload(payload, metadata)
    if err:
        return jsonify({"error": err}), 400

    try:
        result = run_and_store_prediction(g.current_user["id"], cleaned)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503

    return jsonify(result), 201


@prediction_bp.route("/history", methods=["GET"])
@require_auth
def get_history():
    limit_raw = request.args.get("limit", "100")
    try:
        limit = max(1, min(int(limit_raw), 500))
    except ValueError:
        return jsonify({"error": "Invalid limit parameter."}), 400

    records = list_predictions_for_user(g.current_user["id"], limit=limit)
    return jsonify({"history": records, "count": len(records)}), 200


@prediction_bp.route("/history/<int:prediction_id>", methods=["GET"])
@require_auth
def get_history_detail(prediction_id: int):
    record = get_prediction_by_id(prediction_id, g.current_user["id"])
    if not record:
        return jsonify({"error": "Prediction record not found."}), 404
    return jsonify({"prediction": record}), 200


@prediction_bp.route("/history/<int:prediction_id>", methods=["DELETE"])
@require_auth
def delete_history(prediction_id: int):
    deleted = delete_prediction_by_id(prediction_id, g.current_user["id"])
    if not deleted:
        return jsonify({"error": "Prediction record not found."}), 404
    return jsonify({"message": "Prediction record deleted.", "id": prediction_id}), 200
