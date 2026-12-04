# Crop Yield Model Evaluation Report

- **Selected Model:** Random Forest Regressor
- **Model File Size:** 10.67 MB
- **Cleaned Records:** 246,513 (Karnataka: 19,529)

## Model Comparison (Leakage-Free Temporal Holdout: 2012–2014 vs Random 80/20 Split)

| Model | Temporal MAE | Temporal RMSE | Temporal R² | Karnataka Temporal R² | Random 80/20 MAE | Random 80/20 RMSE | Random 80/20 R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linear Regression | 2.4181 | 6.093 | 0.7675 | 0.7899 | 2.2249 | 6.0095 | 0.7555 |
| Decision Tree Regressor | 1.2227 | 4.2626 | 0.8862 | 0.9498 | 0.8433 | 2.7964 | 0.9471 |
| Random Forest Regressor | 1.1513 | 3.8512 | 0.9071 | 0.9619 | 0.7773 | 2.5936 | 0.9545 |

## Major Crop Diagnostics on 2012–2014 Subset (Fitted Pipeline)

| Crop | Samples | Mean Actual (t/ha) | MAE | RMSE |
|---|---:|---:|---:|---:|
| Rice | 2954 | 2.271 | 0.413 | 0.547 |
| Wheat | 1530 | 2.374 | 0.41 | 0.528 |
| Maize | 2806 | 2.445 | 0.48 | 0.694 |
| Ragi | 755 | 1.395 | 0.299 | 0.396 |
| Jowar | 1166 | 1.154 | 0.366 | 0.5 |
| Sugarcane | 1509 | 58.408 | 7.942 | 11.983 |
| Cotton(lint) | 895 | 0.376 | 0.144 | 0.175 |
| Groundnut | 1670 | 1.404 | 0.317 | 0.429 |

## Key Limitations
- Soil properties (N, P, K, pH, soil type), temperature, and fertilizer usage are not present in the source Indian Crop Production & IMD Rainfall datasets.
- Predictions reflect historical district-level averages (1997–2014) and are statistical estimates rather than guaranteed farm-level harvest outcomes.
