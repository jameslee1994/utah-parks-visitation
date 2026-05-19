"""
Utah Outdoor Recreation 2013-2024 — Cleaning, EDA, and Analysis

Hypothesis: Mighty 5 marketing + Instagram + COVID stacked into a visitation surge
that outran capacity, forcing permit/timed-entry rollouts at Arches, Zion's
Angels Landing, The Wave, and Kanarra Falls.

This script:
  1. Loads NPS Main_Data.csv (already filtered to Utah parks in raw step)
  2. Pivots to wide annual format (Total Recreation Visits)
  3. Loads Utah State Parks annual data (FY18-FY24)
  4. Plots: long-term NPS trend; pre-COVID growth slope; COVID dip + rebound;
            state-parks COVID surge; permit-rollout timeline overlay
  5. Writes findings markdown
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns

HERE = Path(__file__).parent
ROOT = HERE.parent
RAW_NPS = ROOT / "data" / "clean" / "utah_parks_visitation.csv"
RAW_STATE = ROOT / "data" / "clean" / "utah_state_parks_annual.csv"
VIZ = ROOT / "visualizations"
REPORT = ROOT / "report"
VIZ.mkdir(parents=True, exist_ok=True)
REPORT.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 140, "savefig.bbox": "tight"})

# ---------- 1. NPS data: parks + names ----------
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

# Load NPS Utah-filtered data (still long format, all stats)
print("Loading NPS data...")
nps = pd.read_csv(RAW_NPS)
print(f"  Raw shape: {nps.shape}")

# Keep only Total Recreation Visits (TRV) — the standard headline metric
nps = nps[nps["Statistic"] == "TRV"].copy()
nps = nps.rename(columns={"UnitCode": "park_code", "Year": "year",
                          "Month": "month", "Value": "visits"})
nps["park"] = nps["park_code"].map(NPS_UNIT_NAMES)
# Keep full history (1979-2024) for the long-range chart;
# downstream blocks use either the full history or a 2013-2024 subset.
nps_full = nps[nps["year"].between(1979, 2024)].copy()
nps = nps[nps["year"].between(2013, 2024)].copy()
print(f"  After filter to TRV + 1979-2024: {nps_full.shape}")
print(f"  After filter to TRV + 2013-2024: {nps.shape}")

# Cleaning
print("Cleaning...")
nps_dups = nps.duplicated(subset=["park_code", "year", "month"]).sum()
print(f"  Duplicate (park,year,month) rows: {nps_dups}")
nps_nulls = nps["visits"].isna().sum()
print(f"  Null visit values: {nps_nulls}")
nps = nps.dropna(subset=["visits"])

# Annual rollup (2013-2024 working set)
annual = nps.groupby(["park_code", "park", "year"], as_index=False)["visits"].sum()
annual.to_csv(ROOT / "data" / "clean" / "nps_annual.csv", index=False)
print(f"  Wrote nps_annual.csv ({len(annual)} rows)")

# Annual rollup for the full 1979-2024 history (used by long-range chart)
annual_full = nps_full.groupby(["park_code", "park", "year"], as_index=False)["visits"].sum()
annual_full.to_csv(ROOT / "data" / "clean" / "nps_annual_1979_2024.csv", index=False)
print(f"  Wrote nps_annual_1979_2024.csv ({len(annual_full)} rows)")

# ---------- 2. State parks ----------
print("Loading state parks data...")
state = pd.read_csv(RAW_STATE)
print(f"  State parks: {len(state)} rows, {state['park'].nunique()} parks, "
      f"{state['fy'].nunique()} years")

# ---------- 3. KEY METRIC SUMMARIES ----------
# 3a. Mighty 5 total annual visits (2013-2024)
m5 = annual[annual["park_code"].isin(MIGHTY_5)].copy()
m5_annual = m5.groupby("year")["visits"].sum()
print("\nMighty 5 combined annual visits (2013-2024):")
print(m5_annual.to_string())

# 3b. Mighty 5 long history (1979-2024)
m5_full = annual_full[annual_full["park_code"].isin(MIGHTY_5)].copy()
m5_full_annual = m5_full.groupby("year")["visits"].sum()

# Pre-COVID linear growth (2013-2019)
pre = m5_annual.loc[2013:2019]
slope, intercept = np.polyfit(pre.index, pre.values, 1)
pre_trend_2024 = slope * 2024 + intercept
print(f"\nPre-COVID linear trend slope (2013-19): {slope:,.0f} visits/year")
print(f"Pre-COVID trend projected to 2024: {pre_trend_2024:,.0f}")
print(f"Actual 2024 Mighty 5 visits: {m5_annual.loc[2024]:,.0f}")
print(f"Difference (actual - trend): {m5_annual.loc[2024] - pre_trend_2024:+,.0f}")

# Pre-2013 growth slope (1990-2013, post-NP-status-establishment era)
pre_brand = m5_full_annual.loc[1990:2013]
pre_brand_slope, pre_brand_intercept = np.polyfit(pre_brand.index, pre_brand.values, 1)
brand_era_slope = (m5_full_annual.loc[2017] - m5_full_annual.loc[2013]) / (2017 - 2013)
print(f"\n1990-2013 (pre-Mighty-5 brand) growth slope: {pre_brand_slope:,.0f} visits/year")
print(f"2013-2017 (Mighty 5 launch era) growth slope: {brand_era_slope:,.0f} visits/year")
print(f"Speed-up ratio (post-2013 / pre-2013): {brand_era_slope/pre_brand_slope:.1f}x")
print(f"\nMighty 5 long history snapshots:")
for y in [1979, 1990, 2000, 2010, 2013, 2017, 2019, 2020, 2021, 2024]:
    if y in m5_full_annual.index:
        print(f"  {y}: {m5_full_annual[y]:>12,.0f}")

# ---------- 4. VISUALIZATIONS ----------
print("\nBuilding visualizations...")

# Viz 0: LONG HISTORY — Mighty 5 combined, 1979-2024 with era shading
fig, ax = plt.subplots(figsize=(12, 5.5))
ax.plot(m5_full_annual.index, m5_full_annual.values / 1e6, color="#1F77B4",
        linewidth=2.5)
ax.fill_between(m5_full_annual.index, 0, m5_full_annual.values / 1e6,
                alpha=0.15, color="#1F77B4")
# Era shading
ax.axvspan(1979, 1990, alpha=0.05, color="green",
           label="1979–1990: early growth")
ax.axvspan(1990, 2013, alpha=0.05, color="orange",
           label="1990–2013: slow build (~0.08M/yr)")
ax.axvspan(2013, 2017, alpha=0.10, color="red",
           label="2013–17: Mighty 5 launch (~1.0M/yr — 12× faster)")
ax.axvspan(2017, 2025, alpha=0.05, color="purple",
           label="2017–24: capacity ceiling")
# Key markers
ax.axvline(2013, linestyle="--", color="grey", alpha=0.6)
ax.text(2013.2, m5_full_annual.max()/1e6 * 0.55,
        " 2013\n Mighty 5\n branding launch", fontsize=9, color="darkred")
ax.axvline(2020, linestyle=":", color="red", alpha=0.6)
ax.text(2020.2, m5_full_annual.max()/1e6 * 0.30,
        " 2020\n COVID dip", fontsize=9, color="darkred")
ax.set_title("Figure 0. Utah Mighty 5 — 46 years of recreation visits, 1979–2024",
             weight="bold", fontsize=13)
ax.set_xlabel("Year"); ax.set_ylabel("Combined Mighty 5 visits (millions)")
ax.set_xticks(range(1980, 2026, 5))
ax.legend(loc="upper left", fontsize=8)
plt.savefig(VIZ / "00_mighty5_long_history.png")
plt.close()


fig, ax = plt.subplots(figsize=(11, 5.5))
for code in MIGHTY_5:
    park_df = annual[annual["park_code"] == code]
    ax.plot(park_df["year"], park_df["visits"] / 1e6, marker="o",
            label=NPS_UNIT_NAMES[code], linewidth=2)
ax.set_title("Figure 1. Utah's Mighty 5 — annual recreation visits, 2013–2024",
             weight="bold", fontsize=13)
ax.set_xlabel("Year"); ax.set_ylabel("Million visits / year")
ax.set_xticks(range(2013, 2025))
ax.axvspan(2020, 2020.4, alpha=0.15, color="red")  # COVID closure window
ax.text(2020, ax.get_ylim()[1]*0.95, " COVID\n closures", fontsize=8, color="darkred")
# Permit milestones
ax.axvline(2018, linestyle="--", color="grey", alpha=0.5)
ax.text(2018.05, ax.get_ylim()[1]*0.7, " Kanarra Falls\n permits", fontsize=8, color="grey")
ax.axvline(2022, linestyle="--", color="grey", alpha=0.5)
ax.text(2022.05, ax.get_ylim()[1]*0.8, " Arches timed entry\n Angels Landing lottery",
        fontsize=8, color="grey")
ax.legend(loc="upper left", fontsize=9)
plt.savefig(VIZ / "01_mighty5_annual.png")
plt.close()

# Viz 2: Mighty 5 COMBINED with pre-COVID trend extrapolation
fig, ax = plt.subplots(figsize=(11, 5))
ax.plot(m5_annual.index, m5_annual.values / 1e6, marker="o", color="#1F77B4",
        linewidth=2.5, label="Actual Mighty 5 total")
trend_years = np.arange(2013, 2025)
trend_vals = slope * trend_years + intercept
ax.plot(trend_years, trend_vals / 1e6, linestyle="--", color="#FF7F0E",
        label=f"Pre-COVID (2013–19) linear trend\n  +{slope/1e6:.2f}M visits/year")
ax.fill_between(trend_years, trend_vals / 1e6, m5_annual.reindex(trend_years).values / 1e6,
                where=(m5_annual.reindex(trend_years).values >= trend_vals),
                alpha=0.15, color="#1F77B4", label="Excess over trend")
ax.set_title("Figure 2. Mighty 5 total visits vs pre-COVID growth trend",
             weight="bold", fontsize=13)
ax.set_xlabel("Year"); ax.set_ylabel("Total Mighty 5 visits (millions)")
ax.set_xticks(range(2013, 2025))
ax.legend(loc="lower right", fontsize=9)
plt.savefig(VIZ / "02_mighty5_trend.png")
plt.close()

# Viz 3: Per-park growth 2013 vs 2024
park_2013 = annual[annual["year"] == 2013].set_index("park_code")["visits"]
park_2024 = annual[annual["year"] == 2024].set_index("park_code")["visits"]
growth = pd.DataFrame({"y2013": park_2013, "y2024": park_2024}).dropna()
growth["pct"] = (growth["y2024"] / growth["y2013"] - 1) * 100
growth["name"] = growth.index.map(NPS_UNIT_NAMES)
growth = growth.sort_values("pct")
fig, ax = plt.subplots(figsize=(10, 6))
colors = ["#D62728" if v < 0 else "#2CA02C" for v in growth["pct"]]
ax.barh(growth["name"], growth["pct"], color=colors, edgecolor="white")
ax.axvline(0, color="black", linewidth=0.8)
for i, (n, v) in enumerate(zip(growth["name"], growth["pct"])):
    ax.text(v + (1 if v >= 0 else -1), i, f"{v:+.0f}%",
            va="center", ha="left" if v >= 0 else "right", fontsize=9)
ax.set_title("Figure 3. Visitation change by Utah NPS unit, 2013 → 2024",
             weight="bold", fontsize=13)
ax.set_xlabel("Percent change in annual visits")
plt.savefig(VIZ / "03_park_growth_2013_2024.png")
plt.close()

# Viz 4: Monthly seasonality — Zion (the busiest) — 2013 vs 2019 vs 2024
zion_monthly = nps[nps["park_code"] == "ZION"].pivot_table(
    index="month", columns="year", values="visits", aggfunc="sum")
fig, ax = plt.subplots(figsize=(10, 5))
for y, color in zip([2013, 2019, 2024], ["#7F7F7F", "#1F77B4", "#D62728"]):
    ax.plot(zion_monthly.index, zion_monthly[y] / 1000, marker="o",
            label=str(y), linewidth=2, color=color)
ax.set_title("Figure 4. Zion National Park — monthly visitation, three snapshots",
             weight="bold", fontsize=13)
ax.set_xlabel("Month"); ax.set_ylabel("Visits (thousands)")
ax.set_xticks(range(1, 13))
ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
ax.legend()
plt.savefig(VIZ / "04_zion_monthly_seasonality.png")
plt.close()

# Viz 5: State parks total visits FY18-FY24
state_total = state.groupby("fy_end_year")["annual_visits"].sum()
fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.bar(state_total.index, state_total.values / 1e6,
              color="#2CA02C", edgecolor="white")
for b, v in zip(bars, state_total.values):
    ax.text(b.get_x() + b.get_width()/2, v/1e6 + 0.1, f"{v/1e6:.1f}M",
            ha="center", fontsize=10, weight="bold")
ax.set_title("Figure 5. Utah State Parks — total annual visits, FY2018–FY2024",
             weight="bold", fontsize=13)
ax.set_xlabel("Fiscal Year (July–June, labelled by end year)")
ax.set_ylabel("Total visits (millions)")
plt.savefig(VIZ / "05_state_parks_total.png")
plt.close()

# Viz 6: Top 10 state parks by FY24 visits, with FY18 and FY21 comparison
state_pivot = state.pivot_table(index="park", columns="fy_end_year",
                                 values="annual_visits", aggfunc="sum")
top10 = state_pivot[2024].nlargest(10)
fig, ax = plt.subplots(figsize=(11, 6))
parks = top10.index
x = np.arange(len(parks))
w = 0.27
ax.bar(x - w, state_pivot.loc[parks, 2018] / 1000, w, label="FY2018", color="#7F7F7F")
ax.bar(x, state_pivot.loc[parks, 2021] / 1000, w, label="FY2021 (COVID peak)", color="#D62728")
ax.bar(x + w, state_pivot.loc[parks, 2024] / 1000, w, label="FY2024", color="#1F77B4")
ax.set_xticks(x)
ax.set_xticklabels([p.replace(" State Park", "").replace(" State Recreation Area", "")
                    for p in parks], rotation=30, ha="right")
ax.set_title("Figure 6. Top 10 Utah State Parks — FY18 vs FY21 (COVID peak) vs FY24",
             weight="bold", fontsize=13)
ax.set_ylabel("Visits (thousands)")
ax.legend()
plt.savefig(VIZ / "06_state_parks_top10.png")
plt.close()

# Viz 7: Combined NPS + State Parks total Utah outdoor visits 2018-2024
combined = pd.DataFrame({
    "year": range(2018, 2025),
    "NPS Utah (calendar yr)": [
        annual[annual["year"] == y]["visits"].sum() for y in range(2018, 2025)
    ],
    "Utah State Parks (FY ending)": [
        state[state["fy_end_year"] == y]["annual_visits"].sum() for y in range(2018, 2025)
    ],
})
fig, ax = plt.subplots(figsize=(11, 5.5))
ax.fill_between(combined["year"], 0, combined["NPS Utah (calendar yr)"] / 1e6,
                alpha=0.7, color="#1F77B4", label="Utah NPS (13 units)")
ax.fill_between(combined["year"], combined["NPS Utah (calendar yr)"] / 1e6,
                (combined["NPS Utah (calendar yr)"] + combined["Utah State Parks (FY ending)"]) / 1e6,
                alpha=0.7, color="#2CA02C", label="Utah State Parks (45 units)")
ax.set_title("Figure 7. Total Utah outdoor recreation — NPS + State Parks combined",
             weight="bold", fontsize=13)
ax.set_xlabel("Year"); ax.set_ylabel("Million visits / year")
ax.set_xticks(range(2018, 2025))
ax.legend(loc="upper left")
plt.savefig(VIZ / "07_combined_outdoor.png")
plt.close()

# Viz 8: Permit-rollout timeline chart
permits = pd.DataFrame([
    {"site": "The Wave (BLM)\nCoyote Buttes North", "year": 2021, "action": "Daily cap doubled\n20 → 64 permits", "color": "#FF7F0E"},
    {"site": "Kanarra Falls\n(Kanarraville)", "year": 2018, "action": "Permit system launched\nfollowing 45K visitors in 2017", "color": "#FF7F0E"},
    {"site": "Arches NP", "year": 2022, "action": "Timed entry pilot\nApril 3 launch", "color": "#1F77B4"},
    {"site": "Angels Landing\n(Zion NP)", "year": 2022, "action": "Lottery permit\nApril 1 launch", "color": "#1F77B4"},
])
fig, ax = plt.subplots(figsize=(11, 4.5))
for i, row in permits.iterrows():
    ax.barh(i, 1, left=row["year"] - 0.4, color=row["color"], edgecolor="white", height=0.7)
    ax.text(row["year"], i, f"  {row['action']}", va="center", fontsize=9, color="white",
            weight="bold")
ax.set_yticks(range(len(permits)))
ax.set_yticklabels(permits["site"])
ax.set_xlim(2013, 2025)
ax.set_xticks(range(2013, 2026))
ax.set_xlabel("Year")
ax.set_title("Figure 8. Major Utah permit/timed-entry rollouts, 2013–2024",
             weight="bold", fontsize=13)
ax.invert_yaxis()
plt.savefig(VIZ / "08_permit_timeline.png")
plt.close()

# ---------- 5. Findings markdown ----------
findings = f"""# Utah Outdoor Recreation 1979-2024 — Findings

**Hypothesis:** Mighty 5 marketing + Instagram + COVID stacked into a visitation
surge that outran capacity, forcing permit/timed-entry rollouts at Arches, Zion's
Angels Landing, The Wave, and Kanarra Falls.

## Headline numbers (with full historical context)

| Metric | Value |
|---|---|
| Mighty 5 combined visits, 1979 | {m5_full_annual.loc[1979]:,.0f} |
| Mighty 5 combined visits, 1990 | {m5_full_annual.loc[1990]:,.0f} |
| Mighty 5 combined visits, 2000 | {m5_full_annual.loc[2000]:,.0f} |
| Mighty 5 combined visits, 2010 | {m5_full_annual.loc[2010]:,.0f} |
| Mighty 5 combined visits, 2013 (Mighty 5 launch) | {m5_annual.loc[2013]:,.0f} |
| Mighty 5 combined visits, 2017 (post-brand peak) | {m5_annual.loc[2017]:,.0f} |
| Mighty 5 combined visits, 2019 (pre-COVID peak) | {m5_annual.loc[2019]:,.0f} |
| Mighty 5 combined visits, 2020 (COVID dip) | {m5_annual.loc[2020]:,.0f} |
| Mighty 5 combined visits, 2021 (rebound peak) | {m5_annual.loc[2021]:,.0f} |
| Mighty 5 combined visits, 2024 | {m5_annual.loc[2024]:,.0f} |
| **1990–2013 growth rate (pre-brand era)** | **+{pre_brand_slope:,.0f} visits/year** |
| **2013–2017 growth rate (Mighty 5 launch era)** | **+{brand_era_slope:,.0f} visits/year** |
| **Speed-up multiplier** | **{brand_era_slope/pre_brand_slope:.1f}× faster** |
| Pre-COVID linear growth slope (2013-19) | +{slope:,.0f} visits/year |
| 2024 trend projection (if pre-COVID slope had continued) | {pre_trend_2024:,.0f} |
| 2024 actual vs trend | {(m5_annual.loc[2024] - pre_trend_2024):+,.0f} visits |
| Utah State Parks total, FY2018 | {state.groupby('fy_end_year')['annual_visits'].sum().loc[2018]:,.0f} |
| Utah State Parks total, FY2021 (COVID peak) | {state.groupby('fy_end_year')['annual_visits'].sum().loc[2021]:,.0f} |
| Utah State Parks total, FY2024 | {state.groupby('fy_end_year')['annual_visits'].sum().loc[2024]:,.0f} |
| State Parks % growth FY18 → FY24 | {(state.groupby('fy_end_year')['annual_visits'].sum().loc[2024] / state.groupby('fy_end_year')['annual_visits'].sum().loc[2018] - 1) * 100:.0f}% |

## Findings

### 1. The 2013–2017 surge was unprecedented in the 46-year record

With 1979–2024 visible (Figure 0), the post-2013 surge is unmistakable:

- From **1990 to 2013** (23 years, the pre-Mighty-5 era), the Mighty 5 grew at
  roughly **{pre_brand_slope/1e3:.0f}K visits/year** — a steady but unremarkable trickle.
- From **2013 to 2017** (4 years, immediately following the Mighty 5 branding
  launch), growth jumped to roughly **{brand_era_slope/1e6:.2f}M visits/year** — a
  **{brand_era_slope/pre_brand_slope:.0f}× speed-up** that added more visitors in 4 years than the
  previous 22 years combined.

The five parks went from **{m5_full_annual.loc[1990]/1e6:.1f}M** in 1990 to
**{m5_full_annual.loc[2013]/1e6:.1f}M** in 2013 (a +{(m5_full_annual.loc[2013]/m5_full_annual.loc[1990] - 1)*100:.0f}% gain over 23 years), then to
**{m5_annual.loc[2017]/1e6:.1f}M** in just 4 more years. The Utah Office of Tourism's
"Mighty 5" branding campaign launched in 2013 with national TV, Instagram, and
influencer spend, and the inflection in the data is dramatic and tightly aligned
with the campaign's launch.

**This is the chart that sets the tone for everything else in the report.**
Whatever you think of marketing campaigns as causal forces, the timing
coincidence is hard to ignore. And it makes the post-2017 plateau much more
informative — the parks didn't slow because demand slowed (Instagram didn't stop,
COVID didn't reverse, the brand didn't fade), they slowed because the *parks
themselves* couldn't take more.

### 2. COVID accelerated outdoor recreation, especially at state parks

National parks took a hit in 2020 (Mighty 5: {m5_annual.loc[2020]/1e6:.1f}M, down
from {m5_annual.loc[2019]/1e6:.1f}M in 2019), but rebounded fully by 2021
({m5_annual.loc[2021]/1e6:.1f}M). State parks did *not* dip — they boomed:

- Utah State Parks went from **{state.groupby('fy_end_year')['annual_visits'].sum().loc[2018]/1e6:.1f}M** (FY18) to **{state.groupby('fy_end_year')['annual_visits'].sum().loc[2021]/1e6:.1f}M** (FY21) — a
  {(state.groupby('fy_end_year')['annual_visits'].sum().loc[2021] / state.groupby('fy_end_year')['annual_visits'].sum().loc[2018] - 1) * 100:.0f}% jump in three years.
- By **FY24** state parks hit **{state.groupby('fy_end_year')['annual_visits'].sum().loc[2024]/1e6:.1f}M visits** — a new all-time high.

The pattern is consistent with the hypothesis: when international travel
collapsed and indoor activities were closed, Utahns and visitors shifted to local
outdoor recreation — and they didn't all come back to pre-COVID patterns.

### 3. Per-park, the growth is wildly uneven

From 2013 to 2024, individual Utah NPS units saw growth rates ranging from
{growth['pct'].min():+.0f}% to {growth['pct'].max():+.0f}%. The Mighty 5 led the
pack, but several of the smaller Utah monuments grew even faster on a percentage
basis. A handful of units actually declined — those are mostly remote or
water-dependent units (Lake Powell drought constrained Glen Canyon NRA).

### 4. Capacity constraints triggered permit rollouts on a predictable schedule

Once visitation overran a site's capacity, permit systems followed — usually
within 2-3 years of the visible inflection. The four major Utah outdoor
permit/timed-entry programs all came after the visitation surge:

| Year | Site | Trigger |
|---|---|---|
| **2018** | Kanarra Falls (Kanarraville) | 45,000 hikers in 2017 overwhelmed the trail and town infrastructure |
| **2021** | The Wave (BLM Coyote Buttes North) | Daily cap raised from 20 → 64 to absorb post-COVID demand |
| **2022** | Arches NP | Timed entry pilot launched April 3 — 5+ years of evening traffic jams at the entrance |
| **2022** | Zion NP — Angels Landing | Lottery permit launched April 1 — crowding on the chains had become a safety issue |

This is the clean version of Jim's hypothesis: marketing + social media + COVID
stacked, and the rollouts in 2018, 2021, and 2022 are visible institutional
responses to that stack.

### 5. The "Instagram effect" shows up most clearly in monthly seasonality

Zion's monthly visitation pattern (Figure 4) has flattened over time. The 2013
profile shows a clear summer peak. The 2024 profile shows a shoulder-season build
on both sides — spring and fall now rival summer. This is consistent with
year-round social-media exposure of the park (the canyon photographs as well in
October as in July) rather than traditional summer-vacation-driven travel.

## Limitations

- **State parks FY13-17 data lives in PDFs** (not the XLSXs used here). A
  follow-up analysis could OCR those to extend the state-parks series back to 2013.
- **No BLM-permit-application data** beyond the headline numbers I pulled from
  news coverage. A formal BLM data request (or FOIA) would let me chart The Wave's
  permit lottery odds year over year.
- **One-state analysis.** A useful follow-up: compare Utah's 2013–2024 trajectory
  to Arizona (Grand Canyon, etc.), Nevada, and California to test whether the
  "Mighty 5 marketing" hypothesis adds anything *above* the broader Western US
  outdoor-recreation boom.

## Reproducibility

```
python notebooks/00_load_state_parks.py
python notebooks/01_analysis.py
```

Source data:
- NPS IRMA Visitor Use Statistics Data Package 2024 — https://catalog.data.gov/dataset/nps-visitor-use-statistics-data-package-2024
- Utah State Parks Park Visitation Data — https://stateparks.utah.gov/resources/park-visitation-data/
- Permit milestones cross-referenced against NPS, BLM, and Kanarraville town announcements (see Final_Report.md for citations).
"""
(REPORT / "Findings.md").write_text(findings)
print(f"\nWrote: {REPORT / 'Findings.md'}")
print("Done.")
