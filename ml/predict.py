"""Inference module for crop yield prediction and production calculation."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Dict, Optional

import joblib
import pandas as pd

from ml.preprocessing import FEATURE_COLUMNS, canonicalize_district

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "saved_model", "crop_yield_model.joblib")
DEFAULT_METADATA_PATH = os.path.join(BASE_DIR, "saved_model", "metadata.json")

ACRES_TO_HECTARES = 0.404686


def convert_area_to_hectares(area: float, unit: str) -> float:
    """Convert area from acres or hectares into hectares."""
    if area <= 0:
        raise ValueError("Land area must be greater than zero.")
    normalized = unit.strip().lower()
    if normalized in ("hectare", "hectares", "ha"):
        return round(float(area), 6)
    if normalized in ("acre", "acres", "ac"):
        return round(float(area) * ACRES_TO_HECTARES, 6)
    raise ValueError(f"Unsupported area unit '{unit}'. Use 'hectares' or 'acres'.")


def calculate_total_production(yield_tonnes_per_ha: float, area_hectares: float) -> float:
    """Compute estimated total production (tonnes) = yield (tonnes/ha) * area (hectares)."""
    return round(float(yield_tonnes_per_ha) * float(area_hectares), 4)


@lru_cache(maxsize=2)
def load_model_bundle(model_path: str = DEFAULT_MODEL_PATH):
    """Load and cache the trained Scikit-learn pipeline."""
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Trained model not found at {model_path}. Run `python -m ml.train_model` first."
        )
    return joblib.load(model_path)


@lru_cache(maxsize=2)
def load_metadata(metadata_path: str = DEFAULT_METADATA_PATH) -> Dict[str, Any]:
    """Load and cache dataset/model metadata."""
    if not os.path.exists(metadata_path):
        raise FileNotFoundError(
            f"Metadata file not found at {metadata_path}. Run `python -m ml.train_model` first."
        )
    with open(metadata_path, "r", encoding="utf-8") as f:
        return json.load(f)


def lookup_historical_rainfall(
    state: str, district: str, season: str, metadata: Optional[Dict[str, Any]] = None
) -> Optional[float]:
    """Return historical median seasonal rainfall (mm) for a location and season if available."""
    meta = metadata or load_metadata()
    canon_dist = canonicalize_district(state, district)
    rain_val = (
        meta.get("rainfall_lookup", {})
        .get(state, {})
        .get(canon_dist, {})
        .get(season)
    )
    if rain_val is not None:
        return float(rain_val)
    state_val = meta.get("state_rainfall_lookup", {}).get(state, {}).get(season)
    return float(state_val) if state_val is not None else None


def predict_yield(
    crop: str,
    state: str,
    district: str,
    season: str,
    area: float,
    area_unit: str = "hectares",
    rainfall_mm: Optional[float] = None,
    year: Optional[int] = None,
    model_path: str = DEFAULT_MODEL_PATH,
    metadata_path: str = DEFAULT_METADATA_PATH,
) -> Dict[str, Any]:
    """Run ML yield prediction (tonnes/ha) and compute expected total production (tonnes)."""
    metadata = load_metadata(metadata_path)
    pipeline = load_model_bundle(model_path)

    canon_district = canonicalize_district(state, district)
    area_hectares = convert_area_to_hectares(area, area_unit)

    hist_rainfall = lookup_historical_rainfall(state, canon_district, season, metadata)
    effective_rainfall = (
        float(rainfall_mm)
        if rainfall_mm is not None
        else (hist_rainfall if hist_rainfall is not None else 850.0)
    )
    if effective_rainfall < 0:
        raise ValueError("Rainfall cannot be negative.")

    effective_year = int(year) if year is not None else int(metadata.get("default_year", 2014))

    input_df = pd.DataFrame(
        [
            {
                "crop": crop.strip(),
                "state": state.strip(),
                "district": canon_district,
                "season": season.strip(),
                "year": effective_year,
                "rainfall_mm": effective_rainfall,
            }
        ],
        columns=FEATURE_COLUMNS,
    )

    raw_pred = float(pipeline.predict(input_df)[0])
    predicted_yield = round(max(0.0, raw_pred), 4)
    expected_production = calculate_total_production(predicted_yield, area_hectares)

    # Benchmark comparison from historical dataset medians
    national_median = metadata.get("crop_median_yield", {}).get(crop.strip())
    karnataka_median = metadata.get("karnataka_crop_median_yield", {}).get(crop.strip())

    advisories = []
    if hist_rainfall is not None and hist_rainfall > 0:
        ratio = effective_rainfall / hist_rainfall
        if ratio < 0.70:
            advisories.append(
                f"Entered rainfall ({effective_rainfall:.0f} mm) is over 30% below the historical "
                f"{season} median ({hist_rainfall:.0f} mm) for {canon_district}; consider supplemental irrigation planning."
            )
        elif ratio > 1.35:
            advisories.append(
                f"Entered rainfall ({effective_rainfall:.0f} mm) is over 35% above the historical "
                f"{season} median ({hist_rainfall:.0f} mm) for {canon_district}; ensure adequate field drainage."
            )
        else:
            advisories.append(
                f"Entered rainfall ({effective_rainfall:.0f} mm) is within typical historical range "
                f"({hist_rainfall:.0f} mm median) for {canon_district} ({season})."
            )

    advisories.append(
        "Note: Yield and production figures are statistical ML estimates based on historical "
        "district-level Indian agricultural and IMD rainfall records, not guaranteed harvest outcomes."
    )

    return {
        "crop": crop.strip(),
        "state": state.strip(),
        "district": canon_district,
        "season": season.strip(),
        "year": effective_year,
        "rainfall_mm": round(effective_rainfall, 2),
        "historical_avg_rainfall_mm": hist_rainfall,
        "area_input": round(float(area), 4),
        "area_unit": area_unit.strip().lower(),
        "area_hectares": round(area_hectares, 4),
        "predicted_yield": predicted_yield,
        "yield_unit": "tonnes/hectare",
        "expected_production": round(expected_production, 4),
        "production_unit": "tonnes",
        "national_median_yield": national_median,
        "karnataka_median_yield": karnataka_median,
        "model_name": metadata.get("best_model", "Random Forest Regressor"),
        "advisories": advisories,
    }
