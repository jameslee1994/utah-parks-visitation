"""
Pull Google Trends data for 8 "Instagram-famous" Utah sites that had no
formal marketing campaign behind them. These isolate the social media
effect from the Mighty 5 advertising effect, since none of these places
were part of any traditional tourism push.

Sites:
  - Kanarra Falls
  - Coyote Buttes North (The Wave)
  - Yant Flat (Candy Cliffs)
  - Toquerville Falls
  - Belly of the Dragon
  - Cosmic Ashtray
  - Wire Pass
  - Peekaboo Slot Canyon
"""
from pathlib import Path
import time
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pytrends.request import TrendReq

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
VIZ = ROOT / "visualizations"
REPORT = ROOT / "report"

sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight"})

ANCHOR_LABEL = "Zion NP"
ANCHOR_QUERY = "Zion National Park"

# Queries — slightly more specific where the bare name has noise potential
# (Belly of the Dragon = also a Game of Thrones reference, Wire Pass = generic,
# The Wave = polluted, etc.). Adding state or feature qualifier where needed.
HIDDEN_GEMS = {
    "Kanarra Falls":           "Kanarra Falls",
    "The Wave (Coyote Buttes)":"Coyote Buttes North",
    "Yant Flat (Candy Cliffs)":"Yant Flat",
    "Toquerville Falls":       "Toquerville Falls",
    "Belly of the Dragon":     "Belly of the Dragon Utah",
    "Cosmic Ashtray":          "Cosmic Ashtray Utah",
    "Wire Pass":               "Wire Pass trailhead",
    "Peekaboo Slot Canyon":    "Peekaboo Slot Canyon",
}

pytrends = TrendReq(hl="en-US", tz=360, timeout=(15, 30))

# Pull each hidden gem on its OWN — each will get a clean 0-100 scale relative
# to its own peak month. Then put them all on one chart for shape comparison.
# (A Zion-anchored query rounds these tiny terms to zero.)
print("Pulling each site independently for clean per-site 0-100 scales...")
series = {}
for label, query in HIDDEN_GEMS.items():
    print(f"  '{query}' ...")
    pytrends.build_payload([query], cat=0,
                           timeframe="2004-01-01 2024-12-31", geo="US")
    df = pytrends.interest_over_time()
    if "isPartial" in df.columns:
        df = df.drop(columns=["isPartial"])
    s = df[query]
    s.name = label
    series[label] = s
    peak_year = s.idxmax().year if s.max() > 0 else None
    print(f"    Peak value: {s.max()}, peak year: {peak_year}, "
          f"early avg (2004-09): {s.loc['2004':'2009'].mean():.1f}, "
          f"recent avg (2019-24): {s.loc['2019':'2024'].mean():.1f}")
    time.sleep(2)

# Also pull Zion once on its own as a reference (same 0-100 self-scaling)
print(f"  '{ANCHOR_QUERY}' ...")
pytrends.build_payload([ANCHOR_QUERY], cat=0,
                       timeframe="2004-01-01 2024-12-31", geo="US")
df_zion = pytrends.interest_over_time()
if "isPartial" in df_zion.columns:
    df_zion = df_zion.drop(columns=["isPartial"])
series[ANCHOR_LABEL] = df_zion[ANCHOR_QUERY].rename(ANCHOR_LABEL)

merged = pd.concat(series.values(), axis=1)
merged.to_csv(DATA / "google_trends_hidden_gems_monthly.csv")

# Annual aggregate
annual = merged.resample("YE").mean()
annual.index = annual.index.year
annual.index.name = "year"
annual.to_csv(DATA / "google_trends_hidden_gems_annual.csv")
print(f"\nAnnual table: {annual.shape[1]} columns")
print(f"Peak search interest (Zion-anchored 0-100):")
print(annual.max().sort_values(ascending=False).to_string())

# === STATIC CHART: hidden gems search trend, each on its own 0-100 scale ===
# Each series is already self-scaled (max=100) since we pulled each individually.
fig, ax = plt.subplots(figsize=(13, 7))

site_cols = [c for c in annual.columns if c != ANCHOR_LABEL]
colors = sns.color_palette("husl", n_colors=len(site_cols))

for color, site in zip(colors, site_cols):
    ax.plot(annual.index, annual[site], color=color, linewidth=2,
            marker="o", markersize=4, label=site)
# Add Zion for shape reference, same self-scaled treatment
ax.plot(annual.index, annual[ANCHOR_LABEL], color="black", linewidth=2.5,
        linestyle="--", label="Zion NP (reference shape)")

# Era / event markers
for yr, lbl, color in [(2010, "Instagram\nlaunch (Oct)", "#E1306C"),
                       (2013, "Mighty 5\nbranding", "#B22222"),
                       (2018, "Kanarra\npermits", "#666"),
                       (2020, "COVID", "#FF0000"),
                       (2022, "Arches +\nAngels Landing\npermits", "#666")]:
    ax.axvline(yr, linestyle=":", color=color, alpha=0.45, linewidth=1.5)
    ax.text(yr + 0.15, 95, lbl, fontsize=8.5, color=color, va="top")

ax.set_title("Figure 14. Instagram-famous Utah sites — search interest, "
             "2004–2024 (each line self-scaled to its own peak = 100)",
             weight="bold", fontsize=13)
ax.set_xlabel("Year")
ax.set_ylabel("Annual Google search interest (% of site's own peak)")
ax.set_xticks(range(2004, 2025, 2))
ax.set_ylim(-2, 110)
ax.legend(loc="upper left", fontsize=9, ncol=2,
          title="Sites are self-scaled so shapes are directly comparable")
ax.axvspan(2020, 2020.4, alpha=0.10, color="red")

plt.tight_layout()
plt.savefig(VIZ / "14_hidden_gems_trends.png")
plt.close()
print(f"\nSaved chart: {VIZ / '14_hidden_gems_trends.png'}")

# Summary stats: when did each site "wake up"?
print("\nWhen each site first hit 50% of its eventual peak:")
for site in site_cols:
    s = annual[site]
    peak = s.max()
    if peak <= 0:
        print(f"  {site}: never hit measurable interest")
        continue
    threshold_year = s[s >= peak * 0.5].index.min()
    early = s.loc[2004:2009].mean()
    recent = s.loc[2019:2024].mean()
    print(f"  {site:30s}: peak={peak:>5.1f}, first hit ≥50% in {threshold_year}, "
          f"early avg={early:.1f}, recent avg={recent:.1f}, "
          f"growth multiple={recent / max(early, 0.5):.1f}×")
