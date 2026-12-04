"""Tests for ML dataset loading, preprocessing, model inference, and unit conversions."""

import os
import pandas as pd
import pytest

from ml.predict import (
    ACRES_TO_HECTARES,
    calculate_total_production,
    convert_area_to_hectares,
    load_metadata,
    load_model_bundle,
    predict_yield,
)
from ml.preprocessing import (
    DEFAULT_CROP_CSV,
    DEFAULT_MERGED_CSV,
    DEFAULT_RAIN_CSV,
    FEATURE_COLUMNS,
    build_preprocessor,
    canonicalize_district,
)


def test_raw_and_cleaned_datasets_exist():
    assert os.path.exists(DEFAULT_CROP_CSV)
    assert os.path.exists(DEFAULT_RAIN_CSV)
    assert os.path.exists(DEFAULT_MERGED_CSV)

    sample = pd.read_csv(DEFAULT_MERGED_CSV, nrows=50)
    for col in FEATURE_COLUMNS + ["yield_tonnes_per_ha"]:
        assert col in sample.columns


def test_preprocessor_transforms_sample_dataframe():
    df = pd.read_csv(DEFAULT_MERGED_CSV, nrows=100)
    pre = build_preprocessor()
    transformed = pre.fit_transform(df[FEATURE_COLUMNS])
    assert transformed.shape[0] == 100
    assert transformed.shape[1] > len(FEATURE_COLUMNS)


def test_karnataka_district_canonicalization():
    assert canonicalize_district("Karnataka", "Belgaum") == "BELAGAVI"
    assert canonicalize_district("Karnataka", "Mysore") == "MYSURU"
    assert canonicalize_district("Karnataka", "Tumkur") == "TUMAKURU"
    # Bijapur in Chhattisgarh must not be rewritten to Vijayapura
    assert canonicalize_district("Chhattisgarh", "Bijapur") == "BIJAPUR"


def test_area_conversion_and_production_calculation():
    ha = convert_area_to_hectares(5.0, "acres")
    assert ha == pytest.approx(5.0 * ACRES_TO_HECTARES, rel=1e-5)
    assert convert_area_to_hectares(3.5, "hectares") == pytest.approx(3.5)

    total = calculate_total_production(2.5, ha)
    assert total == pytest.approx(2.5 * ha, rel=1e-4)

    with pytest.raises(ValueError):
        convert_area_to_hectares(0, "acres")
    with pytest.raises(ValueError):
        convert_area_to_hectares(2.0, "sqkm")


def test_model_loads_and_predicts_real_karnataka_crops():
    bundle = load_model_bundle()
    meta = load_metadata()
    assert bundle is not None
    assert "Karnataka" in meta["states"]

    ragi_res = predict_yield(
        crop="Ragi",
        state="Karnataka",
        district="Bengaluru Rural",
        season="Kharif",
        area=2.0,
        area_unit="acres",
        rainfall_mm=500.0,
        year=2014,
    )
    assert ragi_res["district"] == "BENGALURU RURAL"
    assert ragi_res["area_hectares"] == pytest.approx(2.0 * ACRES_TO_HECTARES, rel=1e-4)
    assert ragi_res["predicted_yield"] > 0
    assert ragi_res["expected_production"] == pytest.approx(
        ragi_res["predicted_yield"] * ragi_res["area_hectares"], rel=1e-3
    )

    sugarcane_res = predict_yield(
        crop="Sugarcane",
        state="Karnataka",
        district="Mandya",
        season="Whole Year",
        area=1.5,
        area_unit="hectares",
    )
    assert sugarcane_res["predicted_yield"] > 20.0
    assert sugarcane_res["expected_production"] == pytest.approx(
        sugarcane_res["predicted_yield"] * 1.5, rel=1e-3
    )
