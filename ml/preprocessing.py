"""Data loading, cleaning, IMD rainfall merging, and preprocessing pipeline for Indian crop yield prediction."""

from __future__ import annotations

import os
import re
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CROP_CSV = os.path.join(BASE_DIR, "dataset", "india_agriculture_crop_production.csv")
DEFAULT_RAIN_CSV = os.path.join(BASE_DIR, "dataset", "imd_rainfall_india.csv")
DEFAULT_MERGED_CSV = os.path.join(BASE_DIR, "dataset", "cleaned_crop_rainfall_india.csv")

CATEGORICAL_FEATURES = ["crop", "state", "district", "season"]
NUMERIC_FEATURES = ["year", "rainfall_mm"]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET_COLUMN = "yield_tonnes_per_ha"

# Official Indian bale weight factors to convert Bales -> Metric Tonnes
# Cotton: 1 bale = 170 kg = 0.17 tonnes; Jute & Mesta: 1 bale = 180 kg = 0.18 tonnes
BALE_TO_TONNES = {
    "Cotton(lint)": 0.17,
    "Jute": 0.18,
    "Mesta": 0.18,
}

# Canonicalize Karnataka district spelling variations across survey years
KARNATAKA_DISTRICT_ALIASES: Dict[str, str] = {
    "BAGALKOT": "BAGALKOTE",
    "BANGALORE RURAL": "BENGALURU RURAL",
    "BANGALORE URBAN": "BENGALURU URBAN",
    "BELGAUM": "BELAGAVI",
    "BELLARY": "BALLARI",
    "BIJAPUR": "VIJAYAPURA",
    "CHAMARAJANAGAR": "CHAMARAJANAGARA",
    "CHIKBALLAPUR": "CHIKKABALLAPURA",
    "CHIKMAGALUR": "CHIKKAMAGALURU",
    "DAKSHIN KANNAD": "DAKSHINA KANNADA",
    "GULBARGA": "KALABURAGI",
    "MYSORE": "MYSURU",
    "SHIMOGA": "SHIVAMOGGA",
    "TUMKUR": "TUMAKURU",
    "UTTAR KANNAD": "UTTARA KANNADA",
    "YADGIR": "YADAGIRI",
}

# District-level IMD meteorological subdivision mapping for Karnataka
KARNATAKA_DISTRICT_SUBDIVISIONS: Dict[str, str] = {
    "DAKSHINA KANNADA": "COASTAL KARNATAKA",
    "UDUPI": "COASTAL KARNATAKA",
    "UTTARA KANNADA": "COASTAL KARNATAKA",
    "BAGALKOTE": "NORTH INTERIOR KARNATAKA",
    "BELAGAVI": "NORTH INTERIOR KARNATAKA",
    "BIDAR": "NORTH INTERIOR KARNATAKA",
    "DHARWAD": "NORTH INTERIOR KARNATAKA",
    "GADAG": "NORTH INTERIOR KARNATAKA",
    "HAVERI": "NORTH INTERIOR KARNATAKA",
    "KALABURAGI": "NORTH INTERIOR KARNATAKA",
    "KOPPAL": "NORTH INTERIOR KARNATAKA",
    "RAICHUR": "NORTH INTERIOR KARNATAKA",
    "VIJAYAPURA": "NORTH INTERIOR KARNATAKA",
    "YADAGIRI": "NORTH INTERIOR KARNATAKA",
    "BALLARI": "SOUTH INTERIOR KARNATAKA",
    "BENGALURU RURAL": "SOUTH INTERIOR KARNATAKA",
    "BENGALURU URBAN": "SOUTH INTERIOR KARNATAKA",
    "CHAMARAJANAGARA": "SOUTH INTERIOR KARNATAKA",
    "CHIKKABALLAPURA": "SOUTH INTERIOR KARNATAKA",
    "CHIKKAMAGALURU": "SOUTH INTERIOR KARNATAKA",
    "CHITRADURGA": "SOUTH INTERIOR KARNATAKA",
    "DAVANGERE": "SOUTH INTERIOR KARNATAKA",
    "HASSAN": "SOUTH INTERIOR KARNATAKA",
    "KODAGU": "SOUTH INTERIOR KARNATAKA",
    "KOLAR": "SOUTH INTERIOR KARNATAKA",
    "MANDYA": "SOUTH INTERIOR KARNATAKA",
    "MYSURU": "SOUTH INTERIOR KARNATAKA",
    "RAMANAGARA": "SOUTH INTERIOR KARNATAKA",
    "SHIVAMOGGA": "SOUTH INTERIOR KARNATAKA",
    "TUMAKURU": "SOUTH INTERIOR KARNATAKA",
}

# State-level IMD meteorological subdivision mapping for all Indian states/UTs
STATE_TO_SUBDIVISIONS: Dict[str, List[str]] = {
    "Andaman and Nicobar Islands": ["ANDAMAN & NICOBAR ISLANDS"],
    "Andhra Pradesh": ["COSTAL ANDHRA PRADESH", "RAYALSEEMA"],
    "Arunachal Pradesh": ["ARUNACHAL PRADESH"],
    "Assam": ["ASSAM & MEGHALAYA"],
    "Bihar": ["BIHAR"],
    "Chandigarh": ["HARYANA, DELHI & CHANDIGARH"],
    "Chhattisgarh": ["CHATTISGARH"],
    "Dadra and Nagar Haveli": ["GUJARAT REGION, DADRA & NAGAR HAVELI"],
    "Daman and Diu": ["SAURASHTRA KUTCH & DIU"],
    "Delhi": ["HARYANA, DELHI & CHANDIGARH"],
    "Goa": ["KOKAN & GOA"],
    "Gujarat": ["GUJARAT REGION, DADRA & NAGAR HAVELI", "SAURASHTRA KUTCH & DIU"],
    "Haryana": ["HARYANA, DELHI & CHANDIGARH"],
    "Himachal Pradesh": ["HIMACHAL PRADESH"],
    "Jammu and Kashmir": ["JAMMU & KASHMIR"],
    "Jharkhand": ["JHARKHAND"],
    "Karnataka": [
        "COASTAL KARNATAKA",
        "NORTH INTERIOR KARNATAKA",
        "SOUTH INTERIOR KARNATAKA",
    ],
    "Kerala": ["KERALA"],
    "Laddakh": ["JAMMU & KASHMIR"],
    "Madhya Pradesh": ["EAST MADHYA PRADESH", "WEST MADHYA PRADESH"],
    "Maharashtra": ["KOKAN & GOA", "MADHYA MAHARASHTRA", "MARATWADA", "VIDARBHA"],
    "Manipur": ["NAGALAND, MANIPUR, MIZORAM,TRIPURA"],
    "Meghalaya": ["ASSAM & MEGHALAYA"],
    "Mizoram": ["NAGALAND, MANIPUR, MIZORAM,TRIPURA"],
    "Nagaland": ["NAGALAND, MANIPUR, MIZORAM,TRIPURA"],
    "Odisha": ["ORISSA"],
    "Puducherry": ["TAMIL NADU & PONDICHERRY"],
    "Punjab": ["PUNJAB"],
    "Rajasthan": ["EAST  RAJASTHAN", "WEST RAJASTHAN"],
    "Sikkim": ["SUB-HIMALAYAN W BENGAL & SIKKIM"],
    "Tamil Nadu": ["TAMIL NADU & PONDICHERRY"],
    "Telangana": ["TELENGANA"],
    "Tripura": ["NAGALAND, MANIPUR, MIZORAM,TRIPURA"],
    "Uttar Pradesh": ["EAST UTTAR PRADESH", "WEST UTTAR PRADESH"],
    "Uttarakhand": ["UTTARANCHAL"],
    "West Bengal": ["GANGETIC WEST BENGAL", "SUB-HIMALAYAN W BENGAL & SIKKIM"],
}


def canonicalize_district(state: str, district: str) -> str:
    """Standardize district spelling while keeping state context safe."""
    cleaned = re.sub(r"\s+", " ", str(district).strip().upper())
    if state.strip().lower() == "karnataka":
        return KARNATAKA_DISTRICT_ALIASES.get(cleaned, cleaned)
    return cleaned


def _parse_start_year(year_value: str) -> int:
    """Extract numeric starting year from strings like '2001-02' or '2012'."""
    match = re.match(r"^\s*(\d{4})", str(year_value))
    if not match:
        raise ValueError(f"Unrecognized year format: {year_value}")
    return int(match.group(1))


def load_and_prepare_rainfall(rain_csv: str = DEFAULT_RAIN_CSV) -> pd.DataFrame:
    """Load IMD rainfall dataset, impute rare missing cells by subdivision median, and compute season rainfall."""
    rain = pd.read_csv(rain_csv)
    rain["SD_Name"] = rain["SD_Name"].astype(str).str.strip()

    numeric_cols = [
        "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
        "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
        "ANNUAL", "JAN-FEB", "Mar-May", "Jun-Sep", "Oct-Dec",
    ]
    for col in numeric_cols:
        rain[col] = pd.to_numeric(rain[col], errors="coerce")
        rain[col] = rain[col].fillna(rain.groupby("SD_Name")[col].transform("median"))
        rain[col] = rain[col].fillna(rain[col].median())

    rain["Kharif_Rain"] = rain["Jun-Sep"]
    rain["Rabi_Rain"] = rain["Oct-Dec"] + rain["JAN-FEB"]
    rain["Summer_Rain"] = rain["Mar-May"]
    rain["Autumn_Rain"] = rain["AUG"] + rain["SEP"] + rain["OCT"]
    rain["Winter_Rain"] = rain["NOV"] + rain["DEC"] + rain["JAN-FEB"]
    rain["WholeYear_Rain"] = rain["ANNUAL"]

    return rain.groupby(["SD_Name", "YEAR"], as_index=False)[
        ["Kharif_Rain", "Rabi_Rain", "Summer_Rain", "Autumn_Rain", "Winter_Rain", "WholeYear_Rain"]
    ].mean()


def _resolve_subdivision(state: str, district: str) -> str:
    """Resolve IMD meteorological subdivision key for a (state, district) pair."""
    if state == "Karnataka" and district in KARNATAKA_DISTRICT_SUBDIVISIONS:
        return KARNATAKA_DISTRICT_SUBDIVISIONS[district]
    subdivs = STATE_TO_SUBDIVISIONS.get(state)
    if not subdivs:
        raise KeyError(f"No IMD subdivision mapping for state '{state}'")
    return "|".join(subdivs)


def load_and_clean_dataset(
    crop_csv: str = DEFAULT_CROP_CSV,
    rain_csv: str = DEFAULT_RAIN_CSV,
    save_cleaned_csv: str | None = DEFAULT_MERGED_CSV,
) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Load raw crop & rainfall datasets, clean, merge, filter outliers, and return DataFrame + audit stats."""
    raw_crop = pd.read_csv(crop_csv)
    initial_rows = len(raw_crop)

    # Drop duplicate rows and missing critical fields
    crop = raw_crop.drop_duplicates().copy()
    duplicates_removed = initial_rows - len(crop)

    crop = crop.dropna(subset=["State", "District", "Crop", "Year", "Season", "Area", "Production"]).copy()
    crop["State"] = crop["State"].astype(str).str.strip()
    crop["Crop"] = crop["Crop"].astype(str).str.strip()
    crop["Season"] = crop["Season"].astype(str).str.strip()
    crop["District"] = [
        canonicalize_district(s, d) for s, d in zip(crop["State"], crop["District"])
    ]
    crop["Area"] = pd.to_numeric(crop["Area"], errors="coerce")
    crop["Production"] = pd.to_numeric(crop["Production"], errors="coerce")
    crop = crop.dropna(subset=["Area", "Production"])
    crop = crop[(crop["Area"] > 0) & (crop["Production"] > 0)].copy()

    # Exclude Coconut ('Nuts' cannot be unambiguously converted to metric tonnes without copra assumptions)
    nuts_excluded = int((crop["Production Units"] == "Nuts").sum())
    crop = crop[crop["Production Units"].isin(["Tonnes", "Bales"])].copy()

    # Convert Bales to Metric Tonnes for Cotton(lint), Jute, Mesta
    bale_factor = crop["Crop"].map(BALE_TO_TONNES).fillna(1.0)
    is_bale = crop["Production Units"] == "Bales"
    conversion_factor = np.where(is_bale, bale_factor, 1.0)
    crop["production_tonnes"] = crop["Production"] * conversion_factor
    crop["yield_tonnes_per_ha"] = crop["production_tonnes"] / crop["Area"]
    crop["year"] = crop["Year"].apply(_parse_start_year)

    # Keep years covered by the IMD rainfall dataset (1997-2014) without fabricating weather data
    rain_tbl = load_and_prepare_rainfall(rain_csv)
    max_rain_year = int(rain_tbl["YEAR"].max())
    min_rain_year = int(rain_tbl["YEAR"].min())
    rows_outside_rain_years = int(((crop["year"] < min_rain_year) | (crop["year"] > max_rain_year)).sum())
    crop = crop[(crop["year"] >= min_rain_year) & (crop["year"] <= max_rain_year)].copy()

    # Build lookup table for single subdivisions and multi-subdivision state averages
    subdiv_lookup = rain_tbl.set_index(["SD_Name", "YEAR"])
    multi_records = []
    for state, subdivs in STATE_TO_SUBDIVISIONS.items():
        if len(subdivs) > 1:
            sub = rain_tbl[rain_tbl["SD_Name"].isin(subdivs)].groupby("YEAR", as_index=False)[
                ["Kharif_Rain", "Rabi_Rain", "Summer_Rain", "Autumn_Rain", "Winter_Rain", "WholeYear_Rain"]
            ].mean()
            sub["SD_KEY"] = "|".join(subdivs)
            multi_records.append(sub)
    rain_single = rain_tbl.rename(columns={"SD_Name": "SD_KEY"})
    rain_combined = pd.concat([rain_single] + multi_records, ignore_index=True)

    crop["sd_key"] = [
        _resolve_subdivision(s, d) for s, d in zip(crop["State"], crop["District"])
    ]
    merged = crop.merge(
        rain_combined,
        left_on=["sd_key", "year"],
        right_on=["SD_KEY", "YEAR"],
        how="inner",
    )

    season_to_rain_col = {
        "Kharif": "Kharif_Rain",
        "Rabi": "Rabi_Rain",
        "Summer": "Summer_Rain",
        "Autumn": "Autumn_Rain",
        "Winter": "Winter_Rain",
        "Whole Year": "WholeYear_Rain",
    }
    merged["rainfall_mm"] = merged["WholeYear_Rain"]
    for season_name, rain_col in season_to_rain_col.items():
        mask = merged["Season"] == season_name
        merged.loc[mask, "rainfall_mm"] = merged.loc[mask, rain_col]

    # Per-crop outlier filtering using Q3 + 3*IQR (removes extreme unit-typo anomalies)
    before_outliers = len(merged)
    q1 = merged.groupby("Crop")["yield_tonnes_per_ha"].transform(lambda s: s.quantile(0.25))
    q3 = merged.groupby("Crop")["yield_tonnes_per_ha"].transform(lambda s: s.quantile(0.75))
    iqr = q3 - q1
    p99 = merged.groupby("Crop")["yield_tonnes_per_ha"].transform(lambda s: s.quantile(0.99))
    upper_bound = np.where(iqr > 0, q3 + 3.0 * iqr, p99)
    merged = merged[merged["yield_tonnes_per_ha"] <= upper_bound].copy()
    outliers_removed = before_outliers - len(merged)

    cleaned = pd.DataFrame(
        {
            "crop": merged["Crop"],
            "state": merged["State"],
            "district": merged["District"],
            "season": merged["Season"],
            "year": merged["year"].astype(int),
            "rainfall_mm": merged["rainfall_mm"].round(2),
            "area_hectares": merged["Area"].round(4),
            "production_tonnes": merged["production_tonnes"].round(4),
            "yield_tonnes_per_ha": merged["yield_tonnes_per_ha"].round(6),
        }
    ).reset_index(drop=True)

    if save_cleaned_csv:
        os.makedirs(os.path.dirname(save_cleaned_csv), exist_ok=True)
        cleaned.to_csv(save_cleaned_csv, index=False)

    stats = {
        "raw_crop_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "nuts_excluded": nuts_excluded,
        "rows_outside_rainfall_years": rows_outside_rain_years,
        "outliers_removed": outliers_removed,
        "final_rows": len(cleaned),
        "karnataka_rows": int((cleaned["state"] == "Karnataka").sum()),
        "unique_crops": int(cleaned["crop"].nunique()),
        "unique_states": int(cleaned["state"].nunique()),
        "unique_districts": int(cleaned["district"].nunique()),
        "year_min": int(cleaned["year"].min()),
        "year_max": int(cleaned["year"].max()),
        "seasons": sorted(cleaned["season"].unique().tolist()),
    }
    return cleaned, stats


def build_preprocessor() -> ColumnTransformer:
    """Create the scikit-learn ColumnTransformer for categorical and numerical features."""
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=True)),
        ]
    )
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
            ("num", numeric_pipeline, NUMERIC_FEATURES),
        ],
        sparse_threshold=0.8,
    )
