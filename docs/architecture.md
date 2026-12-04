# System Architecture & UML Diagrams

## 1. System Architecture Diagram

```mermaid
flowchart LR
    subgraph Mobile["Flutter Mobile Application (Android)"]
        UI["Screens: Login / Dashboard / Predict / Results / History / Profile"]
        Charts["FL Chart Benchmark Visualization"]
        Client["ApiService (HTTP + Bearer Token)"]
    end

    subgraph Backend["Flask REST API Server (Python)"]
        Auth["Auth Blueprint (/register, /login, /profile)"]
        Data["Data Blueprint (/crops, /locations, /health)"]
        Pred["Prediction Blueprint (/predict, /history)"]
        Service["PredictionService + Schema Validation"]
    end

    subgraph Storage["Persistence & ML Inference"]
        SQLite[("SQLite DB\n(users, prediction_history)")]
        ML["Joblib Pipeline\n(OneHotEncoder + StandardScaler + Random Forest)"]
    end

    UI --> Client
    UI --> Charts
    Client -->|JSON over HTTP| Auth
    Client -->|JSON over HTTP| Data
    Client -->|JSON over HTTP| Pred
    Auth --> SQLite
    Pred --> Service
    Service --> ML
    Service --> SQLite
    Data --> ML
```

## 2. Data Flow Diagram (DFD)

```mermaid
flowchart TD
    Farmer(["Farmer User"]) -->|"1. Register / Login"| AuthAPI["Authentication Module"]
    AuthAPI -->|"2. Store/Verify Credentials"| UsersDB[("users table")]
    AuthAPI -->|"3. Signed Bearer Token"| Farmer

    Farmer -->|"4. Crop, State, District, Season, Rainfall, Year, Area"| PredictAPI["Prediction API (/api/predict)"]
    PredictAPI -->|"5. Validate Inputs & Convert Acres -> Hectares"| Service["Prediction Service"]
    Service -->|"6. Transform Features & Predict Yield (t/ha)"| MLModel["Trained Random Forest Pipeline"]
    MLModel -->|"7. Predicted Yield (tonnes/ha)"| Service
    Service -->|"8. Expected Production = Yield × Area (ha)"| Service
    Service -->|"9. Save Prediction Record"| HistDB[("prediction_history table")]
    Service -->|"10. Structured JSON + Advisories"| Farmer
```

## 3. Use Case Diagram

```mermaid
flowchart LR
    Farmer(["Farmer"])
    System["Crop Yield Prediction System"]

    Farmer --> UC1["Register & Login"]
    Farmer --> UC2["Browse Crops & Karnataka Districts"]
    Farmer --> UC3["Enter Farm & Rainfall Inputs"]
    Farmer --> UC4["Predict Crop Yield (t/ha) & Total Production (tonnes)"]
    Farmer --> UC5["Compare Yield via Benchmark Chart"]
    Farmer --> UC6["View & Delete Prediction History"]
    Farmer --> UC7["Configure Server URL & Logout"]

    UC1 -.-> System
    UC2 -.-> System
    UC3 -.-> System
    UC4 -.-> System
    UC5 -.-> System
    UC6 -.-> System
    UC7 -.-> System
```

## 4. Database ER Diagram

```mermaid
erDiagram
    USERS {
        INTEGER id PK
        TEXT name
        TEXT email UK
        TEXT password_hash
        TEXT created_at
    }

    PREDICTION_HISTORY {
        INTEGER id PK
        INTEGER user_id FK
        TEXT crop
        TEXT location
        TEXT season
        TEXT input_data
        REAL predicted_yield
        REAL area_hectares
        REAL expected_production
        TEXT created_at
    }

    USERS ||--o{ PREDICTION_HISTORY : "owns"
```

## 5. ML Workflow Diagram

```mermaid
flowchart TD
    A["Raw Crop Production CSV\n(345,407 rows)"] --> C["Clean, Deduplicate & Standardize Units\n(Bales -> Tonnes; Exclude Nuts)"]
    B["Raw IMD Rainfall CSV\n(1951–2014, 36 Subdivisions)"] --> D["Impute Missing Monthly Cells &\nCompute Seasonal Rainfall"]
    C --> E["Merge by State/Karnataka Subdivision + Year + Season\n(1997–2014)"]
    D --> E
    E --> F["Per-Crop Outlier Filtering (Q3 + 3*IQR)\n-> 246,513 Clean Records"]
    F --> G["Split Without Leakage\n1. Temporal Split (<=2011 vs >=2012)\n2. Random 80/20 Split"]
    G --> H["Train & Compare Models\nLinear Regression | Decision Tree | Random Forest"]
    H --> I["Select Best Model by Temporal RMSE\n(Random Forest Regressor)"]
    I --> J["Refit Pipeline on Full Clean Dataset &\nSave crop_yield_model.joblib + metadata.json"]
```
