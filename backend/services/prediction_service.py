"""Service layer coordinating ML inference, metadata retrieval, and SQLite persistence."""

from __future__ import annotations

from typing import Any, Dict

from flask import current_app

from backend.database import save_prediction
from ml.predict import load_metadata, predict_yield


def get_ml_metadata() -> Dict[str, Any]:
    """Load ML metadata configured for the active Flask app."""
    return load_metadata(current_app.config["METADATA_PATH"])


def run_and_store_prediction(user_id: int, validated_input: Dict[str, Any]) -> Dict[str, Any]:
    """Execute trained ML model prediction, calculate production, and persist in SQLite."""
    result = predict_yield(
        crop=validated_input["crop"],
        state=validated_input["state"],
        district=validated_input["district"],
        season=validated_input["season"],
        area=validated_input["area"],
        area_unit=validated_input["area_unit"],
        rainfall_mm=validated_input.get("rainfall_mm"),
        year=validated_input.get("year"),
        model_path=current_app.config["MODEL_PATH"],
        metadata_path=current_app.config["METADATA_PATH"],
    )

    location_label = f"{result['district']}, {result['state']}"
    input_snapshot = {
        "crop": result["crop"],
        "state": result["state"],
        "district": result["district"],
        "season": result["season"],
        "year": result["year"],
        "rainfall_mm": result["rainfall_mm"],
        "historical_avg_rainfall_mm": result["historical_avg_rainfall_mm"],
        "area_input": result["area_input"],
        "area_unit": result["area_unit"],
        "area_hectares": result["area_hectares"],
        "national_median_yield": result["national_median_yield"],
        "karnataka_median_yield": result["karnataka_median_yield"],
        "model_name": result["model_name"],
        "advisories": result["advisories"],
    }

    saved = save_prediction(
        user_id=user_id,
        crop=result["crop"],
        location=location_label,
        season=result["season"],
        input_data=input_snapshot,
        predicted_yield=result["predicted_yield"],
        area_hectares=result["area_hectares"],
        expected_production=result["expected_production"],
    )

    return {
        "prediction_id": saved["id"],
        "created_at": saved["created_at"],
        **result,
    }
