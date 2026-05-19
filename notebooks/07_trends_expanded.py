"""
Pull Google Trends search-interest data for the 8 lesser Utah NPS units
and the 12 top Utah state parks, using Zion National Park as an anchor in
each batch so the values are cross-batch comparable.

Output: data/clean/google_trends_all_parks_annual.csv
        — wide table, all parks on the same Zion-anchored 0-100 scale
"""
from pathlib import Path
import time
import pandas as pd
import numpy as np
from pytrends.request import TrendReq

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"

# 8 lesser Utah NPS units
LESSER_NPS_QUERIES = {
    "Glen Canyon NRA":     "Glen Canyon National Recreation Area",
    "Natural Bridges NM":  "Natural Bridges National Monument",
    "Cedar Breaks NM":     "Cedar Breaks National Monument",
    "Dinosaur NM":         "Dinosaur National Monument",
    "Hovenweep NM":        "Hovenweep National Monument",
    "Rainbow Bridge NM":   "Rainbow Bridge National Monument",
    "Timpanogos Cave NM":  "Timpanogos Cave National Monument",
    "Golden Spike NHS":    "Golden Spike National Historic Site",
}

# 12 top Utah state parks
STATE_PARK_QUERIES = {
    "Sand Hollow (SP)":         "Sand Hollow State Park",
    "Dead Horse Point (SP)":    "Dead Horse Point State Park",
    "Antelope Island (SP)":     "Antelope Island State Park",
    "Snow Canyon (SP)":         "Snow Canyon State Park",
    "Jordanelle (SP)":          "Jordanelle State Park",
    "Willard Bay (SP)":         "Willard Bay State Park",
    "Wasatch Mountain (SP)":    "Wasatch Mountain State Park",
    "Deer Creek (SP)":          "Deer Creek State Park",
    "Bear Lake (SP)":           "Bear Lake State Park",
    "Goblin Valley (SP)":       "Goblin Valley State Park",
    "Quail Creek (SP)":         "Quail Creek State Park",
    "Utah Lake (SP)":           "Utah Lake State Park",
}

ANCHOR_LABEL = "Zion NP"
ANCHOR_QUERY = "Zion National Park"
TIMEFRAME = "2004-01-01 2024-12-31"

pytrends = TrendReq(hl="en-US", tz=360, timeout=(15, 30))


def pull_batch(query_dict, batch_label):
    """Pull a single Trends query. Zion is always first (anchor)."""
    labels = list(query_dict.keys())
    queries = list(query_dict.values())
    print(f"  Pulling [{batch_label}]: {labels}")
    pytrends.build_payload([ANCHOR_QUERY] + queries, cat=0, timeframe=TIMEFRAME, geo="US")
    df = pytrends.interest_over_time()
    if "isPartial" in df.columns:
        df = df.drop(columns=["isPartial"])
    # Rename columns to labels
    rename = {ANCHOR_QUERY: ANCHOR_LABEL}
    for lbl, q in query_dict.items():
        rename[q] = lbl
    df = df.rename(columns=rename)
    print(f"    Returned {df.shape}; Zion max={df[ANCHOR_LABEL].max()}")
    return df


def chunked(d, size=4):
    items = list(d.items())
    for i in range(0, len(items), size):
        yield dict(items[i:i + size])


# Pull all batches (Zion + up to 4 parks per batch)
print("Pulling lesser NPS in 2 batches...")
lnps_batches = []
for i, chunk in enumerate(chunked(LESSER_NPS_QUERIES, size=4)):
    df = pull_batch(chunk, f"Lesser NPS {i+1}")
    lnps_batches.append(df)
    time.sleep(2)  # small pause to be polite to Google

print("\nPulling state parks in 3 batches...")
sp_batches = []
for i, chunk in enumerate(chunked(STATE_PARK_QUERIES, size=4)):
    df = pull_batch(chunk, f"State Parks {i+1}")
    sp_batches.append(df)
    time.sleep(2)

# Combine, using Zion as anchor.
# Each batch is normalized to 0-100 with the max value across all (keyword, month) = 100.
# Zion is always present, so Zion's series across batches gives a scaling factor.
def merge_batches(batches, anchor_label=ANCHOR_LABEL):
    if not batches:
        return pd.DataFrame()
    # Use the first batch's Zion as the reference. For each subsequent batch,
    # compute the scale ratio so Zion lines up, then scale the OTHER columns
    # by that ratio.
    ref_zion = batches[0][anchor_label]
    merged = batches[0].copy()
    for b in batches[1:]:
        # Match indices
        common = ref_zion.index.intersection(b.index)
        if len(common) < 12:
            print(f"  Warning: small overlap ({len(common)}) when merging batch")
        # Scale factor: median ratio (robust to zeros and outliers)
        ratio_series = ref_zion.loc[common] / b.loc[common, anchor_label].replace(0, np.nan)
        scale = ratio_series.median()
        if not np.isfinite(scale) or scale == 0:
            scale = 1.0
        # Apply scale to all non-anchor columns in this batch
        scaled = b.copy()
        for col in scaled.columns:
            if col != anchor_label:
                scaled[col] = scaled[col] * scale
        # Merge new columns into merged
        for col in scaled.columns:
            if col not in merged.columns and col != anchor_label:
                merged[col] = scaled[col]
    return merged

merged = merge_batches(lnps_batches + sp_batches)
print(f"\nMerged shape: {merged.shape}")
print(f"Park max values (Zion-anchored, 0-100 scale):")
park_max = merged.max().sort_values(ascending=False)
print(park_max.to_string())

# Save monthly
merged.to_csv(DATA / "google_trends_all_parks_monthly.csv")

# Aggregate to annual
annual = merged.resample("YE").mean()
annual.index = annual.index.year
annual.index.name = "year"
annual.to_csv(DATA / "google_trends_all_parks_annual.csv")
print(f"\nWrote annual table with {len(annual.columns)} parks, {len(annual)} years")
