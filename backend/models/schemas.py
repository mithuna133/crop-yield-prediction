"""Input validation schemas for authentication and prediction requests."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_registration_payload(data: Any) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "Request body must be valid JSON."

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(name) < 2 or len(name) > 100:
        return None, "Name must be between 2 and 100 characters."
    if not EMAIL_REGEX.match(email):
        return None, "Please enter a valid email address."
    if len(password) < 6:
        return None, "Password must be at least 6 characters long."

    return {"name": name, "email": email, "password": password}, None


def validate_login_payload(data: Any) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "Request body must be valid JSON."

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not EMAIL_REGEX.match(email):
        return None, "Please enter a valid email address."
    if not password:
        return None, "Password is required."

    return {"email": email, "password": password}, None


def validate_prediction_payload(
    data: Any, metadata: Dict[str, Any]
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(data, dict):
        return None, "Request body must be valid JSON."

    crop = str(data.get("crop", "")).strip()
    state = str(data.get("state", "")).strip()
    district = str(data.get("district", "")).strip()
    season = str(data.get("season", "")).strip()
    area_unit = str(data.get("area_unit", "hectares")).strip().lower()

    if not crop:
        return None, "Crop is required."
    if crop not in metadata.get("crops", []):
        return None, f"Unsupported crop '{crop}'."

    if not state:
        return None, "State is required."
    if state not in metadata.get("states", []):
        return None, f"Unsupported state '{state}'."

    if not district:
        return None, "District is required."

    if not season:
        return None, "Season is required."
    if season not in metadata.get("seasons", []):
        return None, f"Unsupported season '{season}'."

    if area_unit not in ("hectares", "hectare", "ha", "acres", "acre", "ac"):
        return None, "area_unit must be 'acres' or 'hectares'."

    try:
        area = float(data.get("area"))
    except (TypeError, ValueError):
        return None, "Land area must be a valid positive number."
    if area <= 0 or area > 100000:
        return None, "Land area must be greater than 0 and at most 100,000."

    rainfall_raw = data.get("rainfall_mm")
    rainfall_mm: Optional[float] = None
    if rainfall_raw is not None and str(rainfall_raw).strip() != "":
        try:
            rainfall_mm = float(rainfall_raw)
        except (TypeError, ValueError):
            return None, "Rainfall (mm) must be a valid number."
        if rainfall_mm < 0 or rainfall_mm > 15000:
            return None, "Rainfall (mm) must be between 0 and 15,000 mm."

    year_raw = data.get("year")
    year: Optional[int] = None
    if year_raw is not None and str(year_raw).strip() != "":
        try:
            year = int(year_raw)
        except (TypeError, ValueError):
            return None, "Year must be an integer."
        if year < 1990 or year > 2035:
            return None, "Year must be between 1990 and 2035."

    normalized_unit = "acres" if area_unit in ("acres", "acre", "ac") else "hectares"

    return {
        "crop": crop,
        "state": state,
        "district": district,
        "season": season,
        "area": area,
        "area_unit": normalized_unit,
        "rainfall_mm": rainfall_mm,
        "year": year,
    }, None
