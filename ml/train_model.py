"""Train, compare, evaluate, and save crop yield prediction models using Scikit-learn and Joblib."""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from ml.preprocessing import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    build_preprocessor,
    load_and_clean_dataset,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_MODEL_DIR = os.path.join(BASE_DIR, "saved_model")
MODEL_PATH = os.path.join(SAVED_MODEL_DIR, "crop_yield_model.joblib")
METADATA_PATH = os.path.join(SAVED_MODEL_DIR, "metadata.json")
REPORT_PATH = os.path.join(SAVED_MODEL_DIR, "training_report.json")

PRIORITY_CROPS = [
    "Rice",
    "Wheat",
    "Maize",
    "Ragi",
    "Jowar",
    "Sugarcane",
    "Cotton(lint)",
    "Groundnut",
    "Arhar/Tur",
    "Gram",
]


def _make_models() -> Dict[str, Any]:
    return {
        "Linear Regression": LinearRegression(),
        "Decision Tree Regressor": DecisionTreeRegressor(
            max_depth=22,
            min_samples_leaf=5,
            random_state=42,
        ),
        "Random Forest Regressor": RandomForestRegressor(
            n_estimators=60,
            max_depth=24,
            min_samples_leaf=4,
            max_features=0.7,
            random_state=42,
            n_jobs=-1,
        ),
    }


def _evaluate_predictions(y_true: pd.Series, y_pred: np.ndarray) -> Dict[str, float]:
    y_pred_clipped = np.clip(y_pred, 0.0, None)
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred_clipped)), 4),
        "rmse": round(float(root_mean_squared_error(y_true, y_pred_clipped)), 4),
        "r2": round(float(r2_score(y_true, y_pred_clipped)), 4),
    }


def _build_metadata(df: pd.DataFrame, best_model_name: str, training_report: Dict[str, Any]) -> Dict[str, Any]:
    states = sorted(df["state"].unique().tolist())
    if "Karnataka" in states:
        states = ["Karnataka"] + [s for s in states if s != "Karnataka"]

    districts_by_state: Dict[str, List[str]] = {}
    for state, grp in df.groupby("state"):
        districts_by_state[state] = sorted(grp["district"].unique().tolist())

    all_crops = sorted(df["crop"].unique().tolist())
    ordered_crops = [c for c in PRIORITY_CROPS if c in all_crops] + [
        c for c in all_crops if c not in PRIORITY_CROPS
    ]

    seasons_by_crop: Dict[str, List[str]] = {}
    for crop_name, grp in df.groupby("crop"):
        seasons_by_crop[crop_name] = sorted(grp["season"].unique().tolist())

    # Reference rainfall averages (mm) so UI/backend can prefill realistic defaults
    district_season_rain = (
        df.groupby(["state", "district", "season"])["rainfall_mm"].median().round(1)
    )
    rain_lookup: Dict[str, Dict[str, Dict[str, float]]] = {}
    for (st, dist, seas), val in district_season_rain.items():
        rain_lookup.setdefault(st, {}).setdefault(dist, {})[seas] = float(val)

    state_season_rain = (
        df.groupby(["state", "season"])["rainfall_mm"].median().round(1)
    )
    state_rain_lookup: Dict[str, Dict[str, float]] = {}
    for (st, seas), val in state_season_rain.items():
        state_rain_lookup.setdefault(st, {})[seas] = float(val)

    # Crop median yields (tonnes/ha) for reference/comparison in results charts
    crop_median_yield = (
        df.groupby("crop")[TARGET_COLUMN].median().round(3).to_dict()
    )
    karnataka_crop_median_yield = (
        df[df["state"] == "Karnataka"]
        .groupby("crop")[TARGET_COLUMN]
        .median()
        .round(3)
        .to_dict()
    )

    return {
        "best_model": best_model_name,
        "features": FEATURE_COLUMNS,
        "target": TARGET_COLUMN,
        "unit_target": "tonnes/hectare",
        "unsupported_features_note": (
            "Temperature, soil type, and fertilizer quantity are not present in the "
            "public Government of India crop production and IMD rainfall datasets, so "
            "they are not requested or fabricated."
        ),
        "states": states,
        "districts_by_state": districts_by_state,
        "crops": ordered_crops,
        "priority_crops": [c for c in PRIORITY_CROPS if c in all_crops],
        "seasons": sorted(df["season"].unique().tolist()),
        "seasons_by_crop": seasons_by_crop,
        "year_range": {"min": int(df["year"].min()), "max": int(df["year"].max())},
        "default_year": int(df["year"].max()),
        "rainfall_lookup": rain_lookup,
        "state_rainfall_lookup": state_rain_lookup,
        "crop_median_yield": {k: float(v) for k, v in crop_median_yield.items()},
        "karnataka_crop_median_yield": {
            k: float(v) for k, v in karnataka_crop_median_yield.items()
        },
        "dataset_stats": training_report["dataset_stats"],
        "evaluation_summary": training_report["models"],
    }


def train_and_save() -> Dict[str, Any]:
    os.makedirs(SAVED_MODEL_DIR, exist_ok=True)
    print("Loading and cleaning Indian agricultural + IMD rainfall datasets...")
    df, stats = load_and_clean_dataset()
    print(
        f"Cleaned dataset ready: {stats['final_rows']} rows "
        f"({stats['karnataka_rows']} in Karnataka), "
        f"{stats['unique_crops']} crops, {stats['unique_states']} states."
    )

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    # 1. Year-based temporal split (no future leakage): train <= 2011, test >= 2012
    train_mask = df["year"] <= 2011
    test_mask = df["year"] >= 2012
    X_temp_train, y_temp_train = X[train_mask], y[train_mask]
    X_temp_test, y_temp_test = X[test_mask], y[test_mask]

    # 2. Standard random 80/20 split
    X_rand_train, X_rand_test, y_rand_train, y_rand_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    results: Dict[str, Any] = {}
    for name, estimator in _make_models().items():
        print(f"\nTraining {name}...")
        t0 = time.time()

        # Temporal evaluation
        temp_pipe = Pipeline([("preprocessor", build_preprocessor()), ("model", estimator)])
        temp_pipe.fit(X_temp_train, y_temp_train)
        temp_pred = temp_pipe.predict(X_temp_test)
        temp_metrics = _evaluate_predictions(y_temp_test, temp_pred)

        # Karnataka-only subset on temporal test split
        ka_mask = X_temp_test["state"] == "Karnataka"
        ka_metrics = _evaluate_predictions(y_temp_test[ka_mask], temp_pred[ka_mask])

        # Random split evaluation
        rand_estimator = _make_models()[name]
        rand_pipe = Pipeline([("preprocessor", build_preprocessor()), ("model", rand_estimator)])
        rand_pipe.fit(X_rand_train, y_rand_train)
        rand_pred = rand_pipe.predict(X_rand_test)
        rand_metrics = _evaluate_predictions(y_rand_test, rand_pred)

        elapsed = round(time.time() - t0, 2)
        results[name] = {
            "temporal_split": temp_metrics,
            "temporal_karnataka": ka_metrics,
            "random_split": rand_metrics,
            "training_seconds": elapsed,
        }
        print(
            f"  Temporal (>=2012): MAE={temp_metrics['mae']}, RMSE={temp_metrics['rmse']}, R2={temp_metrics['r2']} | "
            f"KA R2={ka_metrics['r2']} | "
            f"Random 80/20: MAE={rand_metrics['mae']}, RMSE={rand_metrics['rmse']}, R2={rand_metrics['r2']} ({elapsed}s)"
        )

    # Select best model by lowest Temporal Split RMSE
    best_model_name = min(
        results.keys(), key=lambda m: results[m]["temporal_split"]["rmse"]
    )
    print(f"\nBest model selected (lowest temporal RMSE): {best_model_name}")

    # Train final production pipeline on full cleaned dataset
    final_estimator = _make_models()[best_model_name]
    final_pipeline = Pipeline(
        [("preprocessor", build_preprocessor()), ("model", final_estimator)]
    )
    final_pipeline.fit(X, y)

    joblib.dump(final_pipeline, MODEL_PATH, compress=3)
    model_size_mb = round(os.path.getsize(MODEL_PATH) / (1024 * 1024), 2)
    print(f"Saved model bundle to {MODEL_PATH} ({model_size_mb} MB)")

    training_report = {
        "dataset_stats": stats,
        "temporal_split_info": {
            "train_years": f"{stats['year_min']}-2011",
            "test_years": f"2012-{stats['year_max']}",
            "train_rows": int(train_mask.sum()),
            "test_rows": int(test_mask.sum()),
            "karnataka_test_rows": int((test_mask & (df["state"] == "Karnataka")).sum()),
        },
        "random_split_info": {
            "train_rows": int(len(X_rand_train)),
            "test_rows": int(len(X_rand_test)),
        },
        "best_model": best_model_name,
        "model_size_mb": model_size_mb,
        "models": results,
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(training_report, f, indent=2)

    metadata = _build_metadata(df, best_model_name, training_report)
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"Saved training report to {REPORT_PATH} and metadata to {METADATA_PATH}")
    return training_report


if __name__ == "__main__":
    train_and_save()
