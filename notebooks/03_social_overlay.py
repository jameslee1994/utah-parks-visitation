"""
Overlay social media launch dates + user-growth curves on the Mighty 5
long-history chart (1979-2024).

Sources for social media user counts (rounded to nearest 100M, widely reported
in company filings and standard reference sources like Statista, DataReportal,
and the platforms' own announcements):
  YouTube  -- launched Feb 2005
  Facebook -- launched Feb 2004
  Instagram -- launched Oct 2010
  TikTok   -- launched globally Aug 2018 (Douyin 2016)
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

sns.set_theme(style="whitegrid")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight"})

# Load Mighty 5 combined annual
nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
M5 = ["ARCH", "BRCA", "CANY", "CARE", "ZION"]
m5 = nps[nps["park_code"].isin(M5)].copy()
m5_annual = m5.groupby("year")["visits"].sum()

# Social media user growth (monthly active users, millions, year-end estimates)
# Compiled from company annual reports, Statista, DataReportal.
social = pd.DataFrame({
    "year":     [2004, 2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024],
    "Facebook": [0,    12,   100,  600,  1056, 1390, 1860, 2320, 2740, 2960, 3070],
    "YouTube":  [0,    20,   100,  500,  1000, 1300, 1500, 1900, 2200, 2500, 2700],
    "Instagram":[0,    0,    0,    1,    100,  300,  600,  1000, 1220, 2000, 2500],
    "TikTok":   [0,    0,    0,    0,    0,    0,    0,    134,  700,  1050, 1580],
})
launches = {
    "Facebook":  (2004, "Feb 2004"),
    "YouTube":   (2005, "Feb 2005"),
    "Instagram": (2010, "Oct 2010"),
    "TikTok":    (2018, "Aug 2018 (global)"),
}

# ===== Figure 11: Mighty 5 long history with social-media overlay =====
fig, ax1 = plt.subplots(figsize=(13, 6.5))

# Primary axis: Mighty 5 visits (millions)
ax1.plot(m5_annual.index, m5_annual.values / 1e6, color="#1F77B4",
         linewidth=3, label="Mighty 5 combined visits (left axis)", zorder=10)
ax1.fill_between(m5_annual.index, 0, m5_annual.values / 1e6, alpha=0.12, color="#1F77B4")
ax1.set_xlabel("Year", fontsize=11)
ax1.set_ylabel("Mighty 5 combined annual visits (millions)", color="#1F77B4", fontsize=11)
ax1.tick_params(axis="y", labelcolor="#1F77B4")
ax1.set_xticks(range(1980, 2026, 5))
ax1.set_xlim(1979, 2025)
ax1.set_ylim(0, 13)

# Secondary axis: social media users (billions)
ax2 = ax1.twinx()
colors = {"Facebook": "#1877F2", "YouTube": "#FF0000",
          "Instagram": "#E1306C", "TikTok": "#000000"}
for plat in ["Facebook", "YouTube", "Instagram", "TikTok"]:
    ax2.plot(social["year"], social[plat] / 1000, marker="o", markersize=4,
             linewidth=1.6, color=colors[plat], alpha=0.85, label=plat, linestyle="--")
ax2.set_ylabel("Social media monthly active users (billions, right axis)",
               color="#555555", fontsize=11)
ax2.set_ylim(0, 4)
ax2.tick_params(axis="y", labelcolor="#555555")
ax2.grid(False)

# Launch markers
for plat, (yr, label) in launches.items():
    ax1.axvline(yr, linestyle=":", linewidth=1.2, color=colors[plat], alpha=0.6, zorder=2)
    ax1.text(yr + 0.15, 12.0, f"{plat}\n{label}",
             fontsize=7.5, color=colors[plat], rotation=0, va="top", ha="left",
             bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1))

# Era shading
ax1.axvspan(2013, 2017, alpha=0.10, color="orange", label="2013–17 Mighty 5 surge")

# Mighty 5 brand launch marker
ax1.axvline(2013, linestyle="--", color="grey", alpha=0.5, zorder=1)
ax1.text(2013.15, 0.4, "2013\nMighty 5\nbranding\nlaunch",
         fontsize=8, color="darkred")

ax1.axvspan(2020, 2020.4, alpha=0.15, color="red")

# Title and legends
ax1.set_title("Figure 11. Utah Mighty 5 visitation overlaid with social media platform growth, 1979–2024",
              weight="bold", fontsize=13)
ax1.legend(loc="upper left", fontsize=9)
ax2.legend(loc="center left", bbox_to_anchor=(0.01, 0.65), fontsize=9, title="Platforms (MAU)")

plt.tight_layout()
plt.savefig(VIZ / "11_social_media_overlay.png")
plt.close()
print(f"Saved: {VIZ / '11_social_media_overlay.png'}")
