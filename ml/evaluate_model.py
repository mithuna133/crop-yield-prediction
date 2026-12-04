"""Evaluate the saved crop yield model across major crops and Karnataka districts."""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

from ml.preprocessing import (
    DEFAULT_MERGED_CSV,
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    load_and_clean_dataset,
)
from ml.train_model import MODEL_PATH, REPORT_PATH, SAVED_MODEL_DIR

EVAL_MD_PATH = os.path.join(SAVED_MODEL_DIR, "evaluation_report.md")


def generate_evaluation_report() -> Dict[str, Any]:
    if not os.path.exists(MODEL_PATH) or not os.path.exists(REPORT_PATH):
        raise FileNotFoundError(
            "Model or training report not found. Run `python -m ml.train_model` first."
        )

    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        training_report = json.load(f)

    if os.path.exists(DEFAULT_MERGED_CSV):
        df = pd.read_csv(DEFAULT_MERGED_CSV)
    else:
        df, _ = load_and_clean_dataset()

    # Evaluate temporal holdout performance per priority crop using the saved model's architecture
    # Note: we report the exact holdout split results from training_report.json AND per-crop error
    # from the fitted model on recent years (2012-2014) for transparency.
    pipeline = joblib.load(MODEL_PATH)
    recent = df[df["year"] >= 2012].copy()
    preds = np.clip(pipeline.predict(recent[FEATURE_COLUMNS]), 0.0, None)
    recent["predicted"] = preds

    focus_crops = [
        "Rice", "Wheat", "Maize", "Ragi", "Jowar",
        "Sugarcane", "Cotton(lint)", "Groundnut",
    ]
    per_crop_rows: List[Dict[str, Any]] = []
    for crop_name in focus_crops:
        sub = recent[recent["crop"] == crop_name]
        if sub.empty:
            continue
        per_crop_rows.append(
            {
                "crop": crop_name,
                "samples": int(len(sub)),
                "mean_actual_t_ha": round(float(sub[TARGET_COLUMN].mean()), 3),
                "mae": round(float(mean_absolute_error(sub[TARGET_COLUMN], sub["predicted"])), 3),
                "rmse": round(float(root_mean_squared_error(sub[TARGET_COLUMN], sub["predicted"])), 3),
                "r2": round(float(r2_score(sub[TARGET_COLUMN], sub["predicted"])), 3),
            }
        )

    lines = [
        "# Crop Yield Model Evaluation Report",
        "",
        f"- **Selected Model:** {training_report['best_model']}",
        f"- **Model File Size:** {training_report['model_size_mb']} MB",
        f"- **Cleaned Records:** {training_report['dataset_stats']['final_rows']:,} "
        f"(Karnataka: {training_report['dataset_stats']['karnataka_rows']:,})",
        "",
        "## Model Comparison (Leakage-Free Temporal Holdout: 2012–2014 vs Random 80/20 Split)",
        "",
        "| Model | Temporal MAE | Temporal RMSE | Temporal R² | Karnataka Temporal R² | Random 80/20 MAE | Random 80/20 RMSE | Random 80/20 R² |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model_name, m in training_report["models"].items():
        t = m["temporal_split"]
        k = m["temporal_karnataka"]
        r = m["random_split"]
        lines.append(
            f"| {model_name} | {t['mae']} | {t['rmse']} | {t['r2']} | {k['r2']} | "
            f"{r['mae']} | {r['rmse']} | {r['r2']} |"
        )

    lines.extend(
        [
            "",
            "## Major Crop Diagnostics on 2012–2014 Subset (Fitted Pipeline)",
            "",
            "| Crop | Samples | Mean Actual (t/ha) | MAE | RMSE |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for row in per_crop_rows:
        lines.append(
            f"| {row['crop']} | {row['samples']} | {row['mean_actual_t_ha']} | "
            f"{row['mae']} | {row['rmse']} |"
        )

    lines.extend(
        [
            "",
            "## Key Limitations",
            "- Soil properties (N, P, K, pH, soil type), temperature, and fertilizer usage are not present in the source Indian Crop Production & IMD Rainfall datasets.",
            "- Predictions reflect historical district-level averages (1997–2014) and are statistical estimates rather than guaranteed farm-level harvest outcomes.",
        ]
    )

    with open(EVAL_MD_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\n".join(lines))
    return {"training_report": training_report, "per_crop": per_crop_rows}


if __name__ == "__main__":
    generate_evaluation_report()
