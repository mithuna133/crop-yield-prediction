# Crop Yield Prediction for Smart Agriculture Using Machine Learning

An end-to-end AI/ML and mobile application that predicts crop yield (**tonnes per hectare**) and estimates total harvest production (**tonnes**) for Indian farmers, with an initial regional focus on **Karnataka**.

---

## 1. Project Introduction

Indian agriculture depends heavily on crop selection, seasonal timing, regional climate, and monsoon rainfall variability. Farmers often lack accessible, data-backed tools to estimate how much yield a specific crop is likely to produce in their district before harvest. This project delivers a complete end-to-end solution combining a **Scikit-learn Random Forest Regressor** trained on real Government of India agricultural statistics and India Meteorological Department (IMD) rainfall records, a **Flask REST API + SQLite** backend, and a **Flutter Android** mobile application.

> **Scope Decision:** This system predicts **crop yield (tonnes/hectare)** and **total production (tonnes)** from tabular agricultural, location, and rainfall parameters — not plant disease classification from leaf photographs.

---

## 2. Problem Statement

Small and medium farmers in India frequently rely on intuition or fragmented regional averages when estimating harvest output, making crop planning, storage preparation, and revenue forecasting difficult. Furthermore, yield (output per unit area) is commonly confused with total farm production (yield × cultivated hectares), leading to planning errors across acres and hectares.

---

## 3. Objectives

1. Acquire, clean, and merge legitimate public Indian crop production records with IMD sub-divisional rainfall data without fabricating missing observations.
2. Train and compare **Linear Regression**, **Decision Tree Regressor**, and **Random Forest Regressor** using leakage-free temporal validation (`1997–2011` train, `2012–2014` test) alongside a standard 80/20 random split.
3. Expose a secure **Flask REST API** with password hashing, bearer-token authentication, strict input validation, SQLite persistence, and real-time ML inference.
4. Build a farmer-friendly **Flutter** mobile application featuring registration, login, dashboard, Karnataka-first cascading dropdowns, acreage-to-hectare conversion, FL Chart visualizations, prediction history, and profile management.

---

## 4. Existing System & Limitations

- **Manual / Heuristic Estimation:** Traditional estimates ignore year-to-year seasonal rainfall variations across coastal and interior Karnataka agro-climatic zones.
- **Static Portals:** Government agricultural bulletins report historical district averages in spreadsheets rather than interactive farm-size production calculators.
- **Frontend-Only Demos:** Many student prototypes hardcode sample numbers instead of running a genuine Scikit-learn pipeline over REST APIs.

---

## 5. Proposed System

The proposed system connects a Flutter mobile client to a Flask backend backed by SQLite and a Joblib-serialized Random Forest pipeline:

- **Yield vs. Total Production Separation:**
  - `Predicted Yield` = ML model output in **tonnes / hectare**
  - `Hectares` = `Acres × 0.404686` (when user enters acres)
  - `Expected Total Production` = `Predicted Yield × Area in Hectares` (**tonnes**)
- **Feature Honesty:** The prediction form only requests inputs genuinely supported by the trained dataset (`Crop`, `State`, `District`, `Season`, `Rainfall (mm)`, `Year`, plus `Land Area` for production calculation).

---

## 6. System Architecture & Diagrams

All architecture and UML diagrams (System Architecture, Data Flow Diagram, Use Case Diagram, Database ER Diagram, and ML Workflow Diagram) are available in [`docs/architecture.md`](docs/architecture.md).

```
Flutter Mobile App (Android)
   │  HTTP + JSON + Bearer Token
   ▼
Flask REST API (backend/app.py)
   ├── Auth & Profile (/api/register, /api/login, /api/profile)
   ├── Reference Data (/api/crops, /api/locations, /api/health)
   └── ML Inference & History (/api/predict, /api/history, /api/history/<id>)
         ├──► Scikit-learn Joblib Pipeline (ml/saved_model/crop_yield_model.joblib)
         └──► SQLite Database (users, prediction_history)
```

---

## 7. Technology Stack

| Layer | Technology |
|---|---|
| Machine Learning & Data | Python 3.9+, Pandas, NumPy, Scikit-learn, Joblib |
| Primary ML Model | Random Forest Regressor |
| Comparison ML Models | Linear Regression, Decision Tree Regressor |
| Backend REST API | Flask, Flask-CORS, Werkzeug, itsdangerous, python-dotenv |
| Database | SQLite (`users`, `prediction_history`) |
| Mobile Application | Flutter & Dart (`http`, `fl_chart`, `shared_preferences`, `intl`) |
| Automated Testing | Pytest (`tests/`), Flutter Test (`mobile_app/test/`) |

---

## 8. Dataset Source & Details

Two real public datasets are combined reproducibly in [`ml/preprocessing.py`](ml/preprocessing.py) (detailed in [`docs/dataset_documentation.md`](docs/dataset_documentation.md)):

1. **India Agriculture Crop Production (DES / Kaggle mirror):**
   - Source URL: `https://raw.githubusercontent.com/dishika123/Crop_analysis_dashboard/main/India%20Agriculture%20Crop%20Production.csv`
   - Raw records: `345,407` rows (`1997-98` to `2020-21`), `36` States/UTs.
2. **IMD Area-Weighted Sub-Divisional Rainfall (`1951–2014`):**
   - Source URL: `https://raw.githubusercontent.com/dishika123/Crop_analysis_dashboard/main/Area_Weighted_Monthly_Seasonal_And_Annual_Rainfall_0.csv`
   - Raw records: `2,301` rows across `36` meteorological subdivisions (including `COASTAL KARNATAKA`, `NORTH INTERIOR KARNATAKA`, and `SOUTH INTERIOR KARNATAKA`).

**Cleaning & Merging Highlights:**
- Standardized units: converted `Cotton(lint)` (`0.17` t/bale) and `Jute`/`Mesta` (`0.18` t/bale) to metric tonnes; excluded `Coconut` (`Nuts`).
- Canonicalized Karnataka district spelling variants across survey years (30 districts).
- Filtered per-crop extreme unit-typo outliers (`Yield > Q3 + 3×IQR`), leaving **`246,513` clean rows** (`19,529` in Karnataka) across `54` crops and `35` states/UTs (`1997–2014`).

---

## 9. ML Algorithm & Model Evaluation Results

The **Random Forest Regressor** builds an ensemble of decision trees trained on bootstrapped subsets with `OneHotEncoder` for categorical variables (`crop`, `state`, `district`, `season`) and `StandardScaler` for numeric features (`year`, `rainfall_mm`).

Actual measured results from [`ml/train_model.py`](ml/train_model.py) (see [`docs/model_evaluation.md`](docs/model_evaluation.md)):

| Model | Temporal MAE (2012–14) | Temporal RMSE (2012–14) | Temporal R² (2012–14) | Karnataka Temporal R² | Random 80/20 MAE | Random 80/20 RMSE | Random 80/20 R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linear Regression | 2.4181 | 6.0930 | 0.7675 | 0.7899 | 2.2249 | 6.0095 | 0.7555 |
| Decision Tree Regressor | 1.2227 | 4.2626 | 0.8862 | 0.9498 | 0.8433 | 2.7964 | 0.9471 |
| **Random Forest Regressor** | **1.1513** | **3.8512** | **0.9071** | **0.9619** | **0.7773** | **2.5936** | **0.9545** |

---

## 10. Database Structure (SQLite)

Initialized automatically in [`backend/database.py`](backend/database.py):

- **`users`**: `id` (PK), `name`, `email` (UNIQUE), `password_hash`, `created_at`
- **`prediction_history`**: `id` (PK), `user_id` (FK -> `users.id` ON DELETE CASCADE), `crop`, `location`, `season`, `input_data` (JSON), `predicted_yield` (t/ha), `area_hectares`, `expected_production` (tonnes), `created_at`

---

## 11. Installation & Execution Steps

### A. Python Environment & ML Model

```bash
cd "Crop yield prediction"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# (Optional) copy environment template and customize SECRET_KEY
cp .env.example .env

# Train and evaluate ML models (generates ml/saved_model/crop_yield_model.joblib)
python -m ml.train_model
python -m ml.evaluate_model
```

### B. Start the Flask Backend

```bash
source .venv/bin/activate
cd backend
python app.py
```

The server starts on `http://0.0.0.0:5001` (reachable locally at `http://127.0.0.1:5001`, avoiding macOS AirPlay Receiver on port 5000).

### C. Run the Flutter Mobile Application

> **Prerequisite:** Install the [Flutter SDK](https://docs.flutter.dev/get-started/install/macos) and Android Studio / Android SDK on macOS, then verify with `flutter doctor`.

```bash
cd mobile_app
flutter pub get
flutter run
```

- **Android Emulator:** Connects to `http://10.0.2.2:5001` by default.
- **Physical Android Phone:** Tap the Server Settings icon on the Login or Profile screen and set `http://<YOUR_MAC_LAN_IP>:5001` (both devices on the same Wi-Fi network).

---

## 12. API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Database & ML model health status |
| `POST` | `/api/register` | Public | Register new farmer account |
| `POST` | `/api/login` | Public | Authenticate farmer & issue Bearer token |
| `GET` | `/api/profile` | Bearer | Get authenticated farmer profile |
| `GET` | `/api/crops` | Public | List supported crops, seasons, and crop medians |
| `GET` | `/api/locations` | Public | List states, districts, and IMD rainfall medians |
| `POST` | `/api/predict` | Bearer | Predict yield (t/ha), compute production (t), save to SQLite |
| `GET` | `/api/history` | Bearer | List authenticated user's prediction records |
| `GET` | `/api/history/<id>` | Bearer | Get single prediction detail (owner-scoped) |
| `DELETE` | `/api/history/<id>` | Bearer | Delete prediction record (owner-scoped) |

---

## 13. Testing Instructions

Run the automated backend, SQLite, and ML test suite:

```bash
source .venv/bin/activate
pytest -v tests/
```

Run Flutter unit tests (requires Flutter SDK):

```bash
cd mobile_app
flutter test
```

---

## 14. Screenshots Section

*(Add captured mobile screenshots from Android Emulator or physical device here after running `flutter run`)*:
- Splash & Login Screen
- Farmer Home Dashboard (Karnataka Crop Medians & Recent Predictions)
- Crop Yield Prediction Form
- Prediction Result & FL Chart Comparison
- Prediction History & Profile Server Settings

---

## 15. Limitations & Future Enhancements

**Limitations:**
- Public source datasets lack soil NPK/pH/soil type, temperature, and fertilizer dosage inputs.
- IMD rainfall coverage ends in 2014; recent-year entries extrapolate historical patterns.
- Predictions are district-scale statistical estimates, not guaranteed farm-level harvest outcomes.

**Future Enhancements:**
- Integrate live district weather APIs (temperature + rainfall forecasts) and Soil Health Card (NPK/pH) data.
- Add Kannada (`ಕನ್ನಡ`) and Hindi localization for broader farmer accessibility.
- Add crop rotation and seasonal water-requirement advisory modules backed by ICAR guidelines.

---

## 16. Conclusion

This project delivers a complete, verified, end-to-end **Crop Yield Prediction** system using genuine Indian agricultural and meteorological datasets, a Random Forest Regressor (`R² = 0.9619` on Karnataka temporal holdout), a secure Flask + SQLite REST backend, and a modern Flutter Android application.
gunicorn>=21.2.0,<24.0.0
