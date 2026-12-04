# Dataset Documentation

## 1. Original Public Data Sources

This project combines two publicly accessible Indian agricultural and meteorological datasets without fabricating any observations:

1. **India Agriculture Crop Production Dataset** (originally compiled from Directorate of Economics & Statistics, Ministry of Agriculture & Farmers Welfare, Government of India / Kaggle mirror):
   - Local file: [`ml/dataset/india_agriculture_crop_production.csv`](../ml/dataset/india_agriculture_crop_production.csv)
   - Download mirror URL: `https://raw.githubusercontent.com/dishika123/Crop_analysis_dashboard/main/India%20Agriculture%20Crop%20Production.csv`
   - Raw size: `345,407` rows, `10` columns (`State`, `District`, `Crop`, `Year`, `Season`, `Area`, `Area Units`, `Production`, `Production Units`, `Yield`).
   - Years covered: `1997-98` through `2020-21`.

2. **India Meteorological Department (IMD) Area-Weighted Sub-Divisional Rainfall Dataset** (`1951–2014`):
   - Local file: [`ml/dataset/imd_rainfall_india.csv`](../ml/dataset/imd_rainfall_india.csv)
   - Download mirror URL: `https://raw.githubusercontent.com/dishika123/Crop_analysis_dashboard/main/Area_Weighted_Monthly_Seasonal_And_Annual_Rainfall_0.csv`
   - Raw size: `2,301` rows, `20` columns (`SD NO.`, `SD_Name`, `YEAR`, `JAN`–`DEC`, `ANNUAL`, `JAN-FEB`, `Mar-May`, `Jun-Sep`, `Oct-Dec`).

## 2. How the Datasets Are Combined (`ml/preprocessing.py`)

- **Karnataka District-Level Meteorological Mapping:** All 30 canonical Karnataka districts are mapped directly to their exact IMD meteorological subdivision (`COASTAL KARNATAKA`, `NORTH INTERIOR KARNATAKA`, or `SOUTH INTERIOR KARNATAKA`), with historic district spelling variants (e.g., `BELGAUM` -> `BELAGAVI`, `MYSORE` -> `MYSURU`, `TUMKUR` -> `TUMAKURU`, `BIJAPUR` -> `VIJAYAPURA`, `GULBARGA` -> `KALABURAGI`) canonicalized safely within Karnataka.
- **All-India State Mapping:** All other Indian states/UTs are mapped to their corresponding IMD sub-divisions (averaged across sub-divisions when a state spans multiple IMD zones).
- **Seasonal Rainfall Alignment:** Each crop record receives the IMD rainfall (in mm) corresponding to its `Season`:
  - `Kharif`: `Jun-Sep`
  - `Rabi`: `Oct-Dec + JAN-FEB`
  - `Summer`: `Mar-May`
  - `Autumn`: `AUG + SEP + OCT`
  - `Winter`: `NOV + DEC + JAN-FEB`
  - `Whole Year`: `ANNUAL`
- **No Weather Fabrication:** Because the IMD file covers up to `2014`, crop rows after `2014` (`89,682` raw rows) are excluded rather than inventing rainfall numbers.

## 3. Unit Standardization & Cleaning Audit

| Cleaning Step | Details / Count |
|---|---|
| Raw crop rows | `345,407` |
| Duplicate rows removed | `0` |
| Missing critical fields / zero Area or Production removed | Filtered prior to merge |
| `Nuts` (`Coconut`) excluded | `2,927` rows (cannot convert whole nuts unambiguously to metric tonnes) |
| `Bales` converted to Metric Tonnes | `Cotton(lint)` × `0.17` t/bale (170 kg); `Jute` & `Mesta` × `0.18` t/bale (180 kg) |
| Per-crop upper outlier filter (`Yield > Q3 + 3×IQR`) | `2,125` extreme records removed |
| **Final cleaned dataset** | **`246,513` rows** (`19,529` in Karnataka), `54` crops, `35` states/UTs |

## 4. Target Variable & Supported Features

- **Target (`yield_tonnes_per_ha`):** `production_tonnes / area_hectares` (tonnes per hectare).
- **Input Features:** `crop`, `state`, `district`, `season`, `year`, `rainfall_mm`.
- **Target Leakage Prevention:** `area_hectares` and `production_tonnes` are **not** included as ML input features. Instead, `area_hectares` is used post-prediction to compute `Expected Production = Predicted Yield × Area (ha)`.
- **Features Intentionally Omitted:** Soil type, N/P/K/pH, temperature, and fertilizer quantities do **not** exist in either source dataset, so they are neither fabricated nor requested in the mobile prediction form.
