
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone

PROJECT_DIR = Path("/Users/ashishmalladi/Documents/Python Coding")
DATA_DIR = PROJECT_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

print("Project folder:", PROJECT_DIR)
print("Saving data to:", DATA_DIR)

# --------------------------------------------------
# 1. DOWNLOAD JHU MEASLES DATA
# --------------------------------------------------

JHU_URL = (
    "https://raw.githubusercontent.com/CSSEGISandData/"
    "measles_data/main/measles_county_all_updates.csv"
)

measles = pd.read_csv(JHU_URL)

required = {
    "location_name",
    "location_id",
    "location_type",
    "date",
    "value"
}

missing = required - set(measles.columns)

if missing:
    raise ValueError(f"Missing JHU columns: {missing}")

measles.to_csv(
    DATA_DIR / "jhu_measles_raw.csv",
    index=False
)

# Clean data types
measles["date"] = pd.to_datetime(
    measles["date"], errors="coerce"
)

measles["value"] = pd.to_numeric(
    measles["value"], errors="coerce"
)

measles["location_id"] = (
    measles["location_id"]
    .astype(str)
    .str.replace(r"\.0$", "", regex=True)
    .str.strip()
)

# Keep original geographic identifiers.
# Only valid five-digit FIPS codes are county matches.
measles["FIPS"] = measles["location_id"].where(
    measles["location_id"].str.fullmatch(r"\d{5}")
)

measles["FIPS"] = measles["FIPS"].str.zfill(5)

# Preserve daily records
measles_daily = measles.copy()

measles_daily.to_csv(
    DATA_DIR / "measles_daily.csv",
    index=False
)

# --------------------------------------------------
# 2. DOWNLOAD CENSUS POPULATION DATA
# --------------------------------------------------

CENSUS_URL = (
    "https://www2.census.gov/programs-surveys/popest/"
    "datasets/2020-2025/counties/totals/"
    "co-est2025-alldata.csv"
)

population = pd.read_csv(
    CENSUS_URL,
    encoding="latin1"
)

population = population[
    population["SUMLEV"] == 50
].copy()

population["FIPS"] = (
    population["STATE"].astype(str).str.zfill(2)
    + population["COUNTY"].astype(str).str.zfill(3)
)

population_clean = population[
    [
        "FIPS",
        "STNAME",
        "CTYNAME",
        "POPESTIMATE2025"
    ]
].copy()

population_clean.rename(
    columns={
        "STNAME": "State",
        "CTYNAME": "County",
        "POPESTIMATE2025": "Population"
    },
    inplace=True
)


population_clean.to_csv(
    DATA_DIR / "us_county_population.csv",
    index=False
)

# --------------------------------------------------
# 3. AGGREGATE REPORTED CASES BY COUNTY
# --------------------------------------------------

# Only aggregate records with actual county FIPS.
county_cases = (
    measles_daily.dropna(subset=["FIPS"])
    .groupby("FIPS", as_index=False)
    .agg(
        Measles_Cases=("value", "sum"),
        Last_Reported_Date=("date", "max")
    )
)

# --------------------------------------------------
# 4. MERGE WITH CENSUS DATA
# --------------------------------------------------

county_data = population_clean.merge(
    county_cases,
    on="FIPS",
    how="left",
    indicator=True
)

# Preserve missing values rather than assuming
# an unmatched county definitely had zero cases.
county_data["Measles_Cases"] = (
    county_data["Measles_Cases"].fillna(0)
)

county_data["Measles_Cases"] = (
    county_data["Measles_Cases"].astype(int)
)

county_data["Cases_Per_100k"] = (
    county_data["Measles_Cases"]
    / county_data["Population"]
    * 100000
)

county_data["Data_Match"] = (
    county_data["_merge"]
    .map({
        "both": "Matched",
        "left_only": "No matching JHU record"
    })
)

county_data.drop(
    columns=["_merge"],
    inplace=True
)

# --------------------------------------------------
# 5. SAVE FINAL DATASET
# --------------------------------------------------

county_data.to_csv(
    DATA_DIR / "us_county_measles_population.csv",
    index=False
)

# --------------------------------------------------
# 6. PRINT SUMMARY
# --------------------------------------------------

print("DATA UPDATE COMPLETE")

print("Last downloaded:", datetime.now(timezone.utc))

print("Total counties:", len(county_data))

print(
    "Total reported county cases:",
    county_data["Measles_Cases"].sum()
)

print(
    "Unmatched counties:",
    (county_data["Data_Match"] != "Matched").sum()
)

print("Files saved to:", DATA_DIR)
