# Model Evaluation Report

All metrics below were measured directly during `python -m ml.train_model` and `python -m ml.evaluate_model` on the `246,513` cleaned records (`ml/saved_model/training_report.json`).

## 1. Validation Strategy

To avoid data leakage from random row splits across adjacent districts in the same year, we evaluated every algorithm using **both**:
1. **Year-Based Temporal Holdout:** Trained on `1997–2011` (`192,704` rows) and tested on unseen future years `2012–2014` (`53,809` rows, including `4,507` Karnataka rows).
2. **Standard Random 80/20 Split:** `197,210` training rows / `49,303` test rows (`random_state=42`).

## 2. Model Comparison Results

| Model | Temporal MAE | Temporal RMSE | Temporal R² | Karnataka Temporal R² | Random 80/20 MAE | Random 80/20 RMSE | Random 80/20 R² | Training Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Linear Regression | 2.4181 | 6.0930 | 0.7675 | 0.7899 | 2.2249 | 6.0095 | 0.7555 | 1.29s |
| Decision Tree Regressor | 1.2227 | 4.2626 | 0.8862 | 0.9498 | 0.8433 | 2.7964 | 0.9471 | 2.13s |
| **Random Forest Regressor** | **1.1513** | **3.8512** | **0.9071** | **0.9619** | **0.7773** | **2.5936** | **0.9545** | **19.15s** |

**Selected Production Model:** `Random Forest Regressor` (`n_estimators=60`, `max_depth=24`, `min_samples_leaf=4`, `max_features=0.7`), saved with preprocessing pipeline to `ml/saved_model/crop_yield_model.joblib` (`10.67 MB`).

## 3. Major Crop Diagnostics (2012–2014 Subset)

| Crop | Samples | Mean Actual (t/ha) | MAE (t/ha) | RMSE (t/ha) |
|---|---:|---:|---:|---:|
| Rice | 2,954 | 2.271 | 0.413 | 0.547 |
| Wheat | 1,530 | 2.374 | 0.410 | 0.528 |
| Maize | 2,806 | 2.445 | 0.480 | 0.694 |
| Ragi | 755 | 1.395 | 0.299 | 0.396 |
| Jowar | 1,166 | 1.154 | 0.366 | 0.500 |
| Sugarcane | 1,509 | 58.408 | 7.942 | 11.983 |
| Cotton(lint) | 895 | 0.376 | 0.144 | 0.175 |
| Groundnut | 1,670 | 1.404 | 0.317 | 0.429 |

*Note:* High-biomass crops such as Sugarcane (~58 t/ha) naturally contribute disproportionately to overall RMSE compared to cereal/pulse crops (~1–2.5 t/ha).

## 4. Limitations & Generalization Notes

- **Missing Agronomic Variables:** Soil nutrient profile (N, P, K, pH, soil type), temperature, irrigation method, and fertilizer dosage are absent from the public dataset, which limits plot-level precision.
- **Historical Year Ceiling (2014):** IMD rainfall records in the combined dataset end in 2014; predicting for recent years extrapolates historical crop-location-rainfall patterns rather than reflecting post-2014 cultivar changes.
- **District Granularity:** Records are aggregated at district level, so predictions represent expected regional yield rather than micro-plot guarantees.
