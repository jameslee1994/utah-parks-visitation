"""
Add Grand Canyon NP (GRCA) to the comparison data.
  - Extract GRCA monthly visits 1979-2024 from the raw NPS CSV
  - Pull Google Trends for "Grand Canyon National Park", "Grand Canyon North Rim",
    "Grand Canyon South Rim" — anchored to Zion for cross-batch comparability
  - Append to data/clean files used by the interactive chart
"""
from pathlib import Path
import time
import pandas as pd
import numpy as np
from pytrends.request import TrendReq

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
RAW = ROOT / "data" / "raw"

# ---- 1. Extract GRCA visits from the raw NPS file ----
print("Extracting GRCA visitation from raw NPS data...")
nps_raw = pd.read_csv(RAW / "nps_main_data.csv")
grca = nps_raw[(nps_raw["UnitCode"] == "GRCA") & (nps_raw["Statistic"] == "TRV")].copy()
grca = grca.rename(columns={"UnitCode": "park_code", "Year": "year",
                            "Month": "month", "Value": "visits"})
grca["park"] = "Grand Canyon NP"
# Annual rollup
grca_annual = grca.groupby(["park_code", "park", "year"], as_index=False)["visits"].sum()
print(f"  GRCA years: {grca_annual['year'].min()}-{grca_annual['year'].max()}, total years: {len(grca_annual)}")
print(f"  GRCA 2024 visits: {grca_annual[grca_annual['year']==2024]['visits'].values[0]:,.0f}")

# Append to the existing nps_annual_1979_2024.csv
nps_existing = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
nps_combined = pd.concat([nps_existing, grca_annual], ignore_index=True)
nps_combined = nps_combined.drop_duplicates(subset=["park_code", "year"])
nps_combined.to_csv(DATA / "nps_annual_1979_2024.csv", index=False)
print(f"  Updated nps_annual_1979_2024.csv (now {len(nps_combined)} rows, "
      f"{nps_combined['park_code'].nunique()} parks)")

# ---- 2. Pull Google Trends for Grand Canyon variants ----
print("\nPulling Google Trends for Grand Canyon variants...")
pytrends = TrendReq(hl="en-US", tz=360, timeout=(15, 30))

# Anchor with Zion to merge with existing trends data
queries = {
    "Zion NP":                  "Zion National Park",
    "Grand Canyon NP":          "Grand Canyon National Park",
    "Grand Canyon — North Rim": "Grand Canyon North Rim",
    "Grand Canyon — South Rim": "Grand Canyon South Rim",
}
pytrends.build_payload(list(queries.values()), cat=0,
                       timeframe="2004-01-01 2024-12-31", geo="US")
df = pytrends.interest_over_time()
if "isPartial" in df.columns:
    df = df.drop(columns=["isPartial"])
df = df.rename(columns={v: k for k, v in queries.items()})
print(f"  Returned: {df.shape}")
print(f"  Peak values (Zion-anchored):")
print(df.max().to_string())

# Read existing combined trends file and merge using Zion as anchor
existing = pd.read_csv(DATA / "google_trends_all_parks_annual.csv", index_col="year")
existing_monthly = pd.read_csv(DATA / "google_trends_all_parks_monthly.csv", index_col=0,
                               parse_dates=True)

# Scale GC columns by Zion ratio
ref_zion = existing_monthly["Zion NP"]
common = ref_zion.index.intersection(df.index)
ratio = (ref_zion.loc[common] / df.loc[common, "Zion NP"].replace(0, np.nan)).median()
print(f"  Zion scale ratio: {ratio:.3f}")
if not np.isfinite(ratio) or ratio == 0:
    ratio = 1.0

for col in ["Grand Canyon NP", "Grand Canyon — North Rim", "Grand Canyon — South Rim"]:
    existing_monthly[col] = df[col] * ratio

existing_monthly.to_csv(DATA / "google_trends_all_parks_monthly.csv")

# Annual aggregate
annual = existing_monthly.resample("YE").mean()
annual.index = annual.index.year
annual.index.name = "year"
annual.to_csv(DATA / "google_trends_all_parks_annual.csv")
print(f"\nUpdated trends files. Total parks tracked: {len(annual.columns)}")
print(f"Grand Canyon peaks (Zion-scaled):")
for col in ["Grand Canyon NP", "Grand Canyon — North Rim", "Grand Canyon — South Rim"]:
    print(f"  {col}: max={annual[col].max():.1f}")
