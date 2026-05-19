"""
Build a multi-panel line chart comparing:
  Panel A: Utah's Mighty 5 NPS units (1979-2024)
  Panel B: 8 lesser Utah NPS units / monuments (1979-2024)
  Panel C: Top 12 Utah State Parks (2010-2024, with some gaps pre-2018)

Also build a single-panel "all parks on one chart" version (log scale, color-coded by tier)
for the user who wants everything in one view.
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
VIZ = ROOT / "visualizations"
VIZ.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight"})

NPS_UNIT_NAMES = {
    "ARCH": "Arches NP",
    "BRCA": "Bryce Canyon NP",
    "CANY": "Canyonlands NP",
    "CARE": "Capitol Reef NP",
    "ZION": "Zion NP",
    "GLCA": "Glen Canyon NRA",
    "NABR": "Natural Bridges NM",
    "CEBR": "Cedar Breaks NM",
    "DINO": "Dinosaur NM",
    "HOVE": "Hovenweep NM",
    "RABR": "Rainbow Bridge NM",
    "TICA": "Timpanogos Cave NM",
    "GOSP": "Golden Spike NHS",
}
MIGHTY_5 = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
LESSER_NPS = ["GLCA", "NABR", "CEBR", "DINO", "HOVE", "RABR", "TICA", "GOSP"]

# Load NPS annual (full 1979-2024)
nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
state = pd.read_csv(DATA / "utah_state_parks_annual.csv")

# Compute top-N state parks by FY24 visitation
top_state = (state[state["fy_end_year"] == 2024]
             .nlargest(12, "annual_visits")["park"].tolist())
print("Top 12 state parks by FY2024 visits:")
for p in top_state:
    print("  ", p)

# ---------- 3-PANEL FIGURE ----------
fig, axes = plt.subplots(3, 1, figsize=(13, 14), sharex=False)

# Mighty 5 palette: warm reds
m5_palette = sns.color_palette("YlOrRd", n_colors=len(MIGHTY_5) + 2)[2:]
# Lesser NPS palette: cool blues/greens
lnps_palette = sns.color_palette("crest", n_colors=len(LESSER_NPS))
# State parks palette: distinct from above
sp_palette = sns.color_palette("husl", n_colors=len(top_state))

# Panel A: Mighty 5
ax = axes[0]
for color, code in zip(m5_palette, MIGHTY_5):
    df = nps[nps["park_code"] == code].sort_values("year")
    ax.plot(df["year"], df["visits"] / 1e6, label=NPS_UNIT_NAMES[code],
            marker="o", markersize=3, linewidth=2, color=color)
ax.set_title("A. Utah's Mighty 5 National Parks — annual recreation visits, 1979–2024",
             weight="bold", fontsize=12)
ax.set_ylabel("Visits (millions)")
ax.set_xticks(range(1980, 2026, 5))
ax.legend(loc="upper left", fontsize=9, ncol=2)
ax.axvspan(2020, 2020.4, alpha=0.15, color="red")

# Panel B: Lesser Utah NPS units
ax = axes[1]
for color, code in zip(lnps_palette, LESSER_NPS):
    df = nps[nps["park_code"] == code].sort_values("year")
    ax.plot(df["year"], df["visits"] / 1e3, label=NPS_UNIT_NAMES[code],
            marker="o", markersize=3, linewidth=1.8, color=color)
ax.set_title("B. Lesser Utah NPS units (monuments + recreation areas) — annual visits, 1979–2024",
             weight="bold", fontsize=12)
ax.set_ylabel("Visits (thousands)")
ax.set_xticks(range(1980, 2026, 5))
ax.legend(loc="upper right", fontsize=9, ncol=2)
ax.axvspan(2020, 2020.4, alpha=0.15, color="red")

# Panel C: Top 12 Utah State Parks (whatever years we have)
ax = axes[2]
for color, park in zip(sp_palette, top_state):
    df = state[state["park"] == park].sort_values("fy_end_year")
    if len(df) < 2:
        continue
    ax.plot(df["fy_end_year"], df["annual_visits"] / 1e3, label=park,
            marker="o", markersize=3, linewidth=1.8, color=color)
ax.set_title("C. Top 12 Utah State Parks — annual visits, 2010–2024 "
             "(calendar yr 2010-13, fiscal yr 2014-24)",
             weight="bold", fontsize=12)
ax.set_ylabel("Visits (thousands)")
ax.set_xlabel("Year")
ax.set_xticks(range(2010, 2026, 2))
ax.legend(loc="upper left", fontsize=8, ncol=2)

plt.suptitle("Utah Outdoor Recreation: Mighty 5 vs Lesser NPS Units vs Top State Parks",
             fontsize=14, weight="bold", y=0.998)
plt.tight_layout()
plt.savefig(VIZ / "09_three_panel_comparison.png")
plt.close()

# ---------- SINGLE-PANEL "EVERYTHING ON ONE CHART" (LOG SCALE) ----------
fig, ax = plt.subplots(figsize=(14, 8))

# Mighty 5 — thick warm-red lines
for color, code in zip(m5_palette, MIGHTY_5):
    df = nps[nps["park_code"] == code].sort_values("year")
    ax.plot(df["year"], df["visits"], label=f"⬣ {NPS_UNIT_NAMES[code]}",
            linewidth=3, color=color, zorder=10)

# Lesser NPS — medium-weight cool lines, dashed
for color, code in zip(lnps_palette, LESSER_NPS):
    df = nps[nps["park_code"] == code].sort_values("year")
    ax.plot(df["year"], df["visits"], label=f"◇ {NPS_UNIT_NAMES[code]}",
            linewidth=1.6, color=color, linestyle="--", alpha=0.85, zorder=5)

# Top state parks — thin dotted lines
for color, park in zip(sp_palette, top_state):
    df = state[state["park"] == park].sort_values("fy_end_year")
    if len(df) < 2:
        continue
    ax.plot(df["fy_end_year"], df["annual_visits"],
            label=f"• {park.replace(' State Park','')}",
            linewidth=1.4, color=color, linestyle=":", alpha=0.8, zorder=1)

ax.set_yscale("log")
ax.set_title("Figure 10. Utah Outdoor Recreation — every park on one chart (log scale)",
             weight="bold", fontsize=13)
ax.set_xlabel("Year"); ax.set_ylabel("Annual visits (log scale)")
ax.set_xticks(range(1980, 2026, 5))
ax.axvspan(2020, 2020.4, alpha=0.15, color="red")
# Custom legend organization: 3 columns of types
ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, ncol=1,
          title="⬣ Mighty 5  ◇ Lesser NPS  • State Parks")
plt.tight_layout()
plt.savefig(VIZ / "10_all_parks_log_scale.png")
plt.close()

print("\nSaved:")
print(f"  {VIZ / '09_three_panel_comparison.png'}")
print(f"  {VIZ / '10_all_parks_log_scale.png'}")
