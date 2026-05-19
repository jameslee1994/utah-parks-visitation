"""
Pull Google Trends search-interest data for the Mighty 5 (2004-2024)
and overlay onto the visitation chart. Compute Pearson and Spearman
correlations between annual search interest and annual visitation.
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

MIGHTY_5_QUERIES = {
    "Arches NP":       "Arches National Park",
    "Bryce Canyon NP": "Bryce Canyon National Park",
    "Canyonlands NP":  "Canyonlands National Park",
    "Capitol Reef NP": "Capitol Reef National Park",
    "Zion NP":         "Zion National Park",
}

pytrends = TrendReq(hl='en-US', tz=360, timeout=(15, 30))
TIMEFRAME = '2004-01-01 2024-12-31'
GEO = 'US'

all_data = {}
# Google Trends allows up to 5 keywords per query — but the values get normalized
# RELATIVE to each other in that query. To get cross-park comparable numbers we
# need a single 5-keyword query. To get strong within-park signal we'd query
# each park alone. We do BOTH and keep the 5-park query for cross-park comparison.
print("Pulling 5-park batch (cross-park comparable scale)...")
kws = list(MIGHTY_5_QUERIES.values())
pytrends.build_payload(kws, cat=0, timeframe=TIMEFRAME, geo=GEO, gprop='')
batch_df = pytrends.interest_over_time().drop(columns=['isPartial'])
print(f"  Got {batch_df.shape[0]} months across {batch_df.shape[1]} parks")
print(f"  Max value in batch: {batch_df.max().max()}")
print(f"  Park-level max: ")
print(batch_df.max().to_string())

batch_df.to_csv(DATA / "google_trends_mighty5_monthly.csv")
print(f"  Wrote: google_trends_mighty5_monthly.csv")

# Aggregate to annual mean search interest (0-100 scale relative to Zion's peak month)
annual = batch_df.resample("YE").mean()
annual.index = annual.index.year
annual.index.name = "year"
annual.to_csv(DATA / "google_trends_mighty5_annual.csv")

# Load NPS visitation
nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
nps_pivot = nps.pivot_table(index="year", columns="park", values="visits", aggfunc="sum")

# Align column names
park_map = {
    "Arches National Park": "Arches NP",
    "Bryce Canyon National Park": "Bryce Canyon NP",
    "Canyonlands National Park": "Canyonlands NP",
    "Capitol Reef National Park": "Capitol Reef NP",
    "Zion National Park": "Zion NP",
}
annual = annual.rename(columns=park_map)
annual.to_csv(DATA / "google_trends_mighty5_annual.csv")

# ===== CORRELATIONS =====
print("\nCorrelations between annual search interest and annual visitation (2004-2024):")
correlations = []
for park in ["Arches NP", "Bryce Canyon NP", "Canyonlands NP", "Capitol Reef NP", "Zion NP"]:
    if park not in annual.columns or park not in nps_pivot.columns:
        continue
    joined = pd.concat([annual[park].rename("trends"),
                        nps_pivot[park].rename("visits")], axis=1).dropna()
    joined = joined.loc[2004:2024]
    pearson = joined["trends"].corr(joined["visits"], method="pearson")
    spearman = joined["trends"].corr(joined["visits"], method="spearman")
    correlations.append({
        "park": park,
        "n_years": len(joined),
        "pearson_r": round(pearson, 3),
        "spearman_rho": round(spearman, 3),
    })
    print(f"  {park}: n={len(joined)}, Pearson r = {pearson:+.3f}, Spearman rho = {spearman:+.3f}")

corr_df = pd.DataFrame(correlations)
corr_df.to_csv(REPORT / "google_trends_correlations.csv", index=False)

# Mighty 5 combined trends index (sum of 5)
annual["Mighty 5 combined"] = annual[list(park_map.values())].sum(axis=1)
m5_visits = nps_pivot[list(park_map.values())].sum(axis=1).rename("visits")
m5_corr = annual["Mighty 5 combined"].corr(m5_visits.loc[2004:2024], method="pearson")
m5_corr_s = annual["Mighty 5 combined"].corr(m5_visits.loc[2004:2024], method="spearman")
print(f"\nMighty 5 combined: Pearson r = {m5_corr:+.3f}, Spearman rho = {m5_corr_s:+.3f}")

# ===== FIGURE 12: Combined trends vs visits =====
fig, ax1 = plt.subplots(figsize=(13, 6))
ax1.plot(m5_visits.index, m5_visits.values / 1e6, color="#1F77B4",
         linewidth=3, label="Mighty 5 combined visits", marker="o", markersize=4)
ax1.set_xlabel("Year"); ax1.set_ylabel("Visits (millions)", color="#1F77B4")
ax1.tick_params(axis="y", labelcolor="#1F77B4")
ax1.set_xticks(range(2004, 2025, 2))

ax2 = ax1.twinx()
ax2.plot(annual.index, annual["Mighty 5 combined"], color="#FF7F0E",
         linewidth=2, label="Combined Google search interest (right axis)",
         marker="s", markersize=4, linestyle="--")
ax2.set_ylabel("Sum of Google search interest indices (Mighty 5)", color="#FF7F0E")
ax2.tick_params(axis="y", labelcolor="#FF7F0E")
ax2.grid(False)

ax1.set_title(f"Figure 12. Mighty 5 visits vs Google search interest "
              f"(Pearson r = {m5_corr:+.3f})",
              weight="bold", fontsize=12)
fig.legend(loc="upper left", bbox_to_anchor=(0.07, 0.96))
ax1.axvspan(2020, 2020.4, alpha=0.15, color="red")
plt.tight_layout()
plt.savefig(VIZ / "12_trends_vs_visits.png")
plt.close()

# ===== FIGURE 13: Per-park scatter =====
fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharex=False, sharey=False)
axes = axes.flatten()
parks = ["Arches NP", "Bryce Canyon NP", "Canyonlands NP",
         "Capitol Reef NP", "Zion NP"]
for i, park in enumerate(parks):
    ax = axes[i]
    joined = pd.concat([annual[park].rename("trends"),
                        nps_pivot[park].rename("visits")], axis=1).dropna()
    joined = joined.loc[2004:2024]
    # Color points by year (older = darker)
    sc = ax.scatter(joined["trends"], joined["visits"] / 1e6,
                    c=joined.index, cmap="viridis", s=60, edgecolor="white")
    r = joined["trends"].corr(joined["visits"])
    # Trendline
    if joined["trends"].std() > 0:
        z = np.polyfit(joined["trends"], joined["visits"] / 1e6, 1)
        x_line = np.linspace(joined["trends"].min(), joined["trends"].max(), 50)
        ax.plot(x_line, z[0]*x_line + z[1], "--", color="grey", alpha=0.6)
    ax.set_title(f"{park}\nPearson r = {r:+.2f}", fontsize=10)
    ax.set_xlabel("Annual Google search interest")
    ax.set_ylabel("Annual visits (M)")

# Hide last subplot, use it for colorbar legend
axes[5].axis("off")
cbar = fig.colorbar(sc, ax=axes[5], orientation="vertical", fraction=0.4, pad=0.05)
cbar.set_label("Year")

plt.suptitle("Figure 13. Per-park scatter: Google search interest vs annual visits, 2004-2024",
             weight="bold", fontsize=13, y=1.0)
plt.tight_layout()
plt.savefig(VIZ / "13_trends_scatter.png")
plt.close()

print("\nSaved figures 12 and 13.")
print("\nDone.")
