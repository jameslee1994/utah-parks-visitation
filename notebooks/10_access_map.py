"""
Geographic heat map: park visitation vs ease of access.

For each Utah outdoor recreation site:
  - lat/lon (compiled from public sources)
  - 2024 visitation
  - distance to nearest major airport (great-circle, miles)
  - distance to nearest interstate (great-circle to nearest line waypoint)

Bubble size = visits. Bubble color = miles to nearest major airport
(red = remote, green = close). Airport markers + interstate lines overlay.

Output: an interactive HTML file (Plotly scattergeo) plus a static PNG summary.
"""
from pathlib import Path
import math
import pandas as pd
import numpy as np
import plotly.graph_objects as go

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = ROOT / "data" / "clean"
VIZ = ROOT / "visualizations"
VIZ.mkdir(parents=True, exist_ok=True)

# ---------- 1. Park coordinates ----------
PARKS = [
    # (label, lat, lon, tier)
    ("Arches NP",              38.7331, -109.5925, "Mighty 5"),
    ("Bryce Canyon NP",        37.5930, -112.1871, "Mighty 5"),
    ("Canyonlands NP",         38.3269, -109.8783, "Mighty 5"),
    ("Capitol Reef NP",        38.3000, -111.2700, "Mighty 5"),
    ("Zion NP",                37.2982, -113.0263, "Mighty 5"),

    ("Glen Canyon NRA",        37.0000, -111.5000, "Lesser NPS"),
    ("Natural Bridges NM",     37.6094, -109.9667, "Lesser NPS"),
    ("Cedar Breaks NM",        37.6361, -112.8369, "Lesser NPS"),
    ("Dinosaur NM",            40.4000, -109.0000, "Lesser NPS"),
    ("Hovenweep NM",           37.3833, -109.0833, "Lesser NPS"),
    ("Rainbow Bridge NM",      37.0772, -110.9642, "Lesser NPS"),
    ("Timpanogos Cave NM",     40.4406, -111.7081, "Lesser NPS"),
    ("Golden Spike NHS",       41.6175, -112.5494, "Lesser NPS"),

    ("Grand Canyon NP",        36.0544, -112.1401, "Nearby NPS"),

    ("Sand Hollow SP",         37.1264, -113.3692, "State Park"),
    ("Dead Horse Point SP",    38.4783, -109.7406, "State Park"),
    ("Antelope Island SP",     41.0567, -112.2167, "State Park"),
    ("Snow Canyon SP",         37.2057, -113.6388, "State Park"),
    ("Jordanelle SP",          40.6128, -111.4256, "State Park"),
    ("Willard Bay SP",         41.4006, -112.0703, "State Park"),
    ("Wasatch Mountain SP",    40.5358, -111.4789, "State Park"),
    ("Deer Creek SP",          40.4131, -111.5278, "State Park"),
    ("Bear Lake SP",           41.9522, -111.3936, "State Park"),
    ("Goblin Valley SP",       38.5644, -110.7058, "State Park"),
    ("Quail Creek SP",         37.1842, -113.3939, "State Park"),
    ("Utah Lake SP",           40.2272, -111.7311, "State Park"),

    ("Kanarra Falls",          37.5333, -113.1733, "Hidden Gem"),
    ("The Wave (Coyote Buttes)",36.9956,-112.0061, "Hidden Gem"),
    ("Yant Flat",              37.2700, -113.5900, "Hidden Gem"),
    ("Toquerville Falls",      37.3000, -113.2900, "Hidden Gem"),
    ("Belly of the Dragon",    37.2700, -112.6600, "Hidden Gem"),
    ("Cosmic Ashtray",         37.6000, -111.6000, "Hidden Gem"),
    ("Wire Pass",              37.0167, -111.9233, "Hidden Gem"),
    ("Peekaboo Slot Canyon",   37.0353, -112.4836, "Hidden Gem"),
]
parks_df = pd.DataFrame(PARKS, columns=["park", "lat", "lon", "tier"])

# ---------- 2. Airport coordinates ----------
AIRPORTS = [
    ("SLC — Salt Lake City Intl",   40.7884, -111.9778, "major"),
    ("LAS — Las Vegas Harry Reid",  36.0840, -115.1537, "major"),
    ("PHX — Phoenix Sky Harbor",    33.4373, -112.0078, "major"),
    ("GJT — Grand Junction Regional",39.1224, -108.5267,"regional"),
    ("SGU — St George Regional",    37.0364, -113.5106, "regional"),
    ("CDC — Cedar City Regional",   37.7011, -113.0982, "regional"),
    ("FLG — Flagstaff Pulliam",     35.1404, -111.6694, "regional"),
    ("PGA — Page Municipal",        36.9261, -111.4483, "regional"),
    ("CNY — Canyonlands Field",     38.7547, -109.7547, "regional"),
]
airports_df = pd.DataFrame(AIRPORTS, columns=["airport", "lat", "lon", "size"])

# ---------- 3. Interstate waypoints (drawn as polylines) ----------
# Each interstate is a sequence of (lat, lon) points
INTERSTATES = {
    "I-15": [(36.10, -115.15), (37.10, -113.58), (37.68, -113.06),  # LAS - St George - Cedar City
             (38.30, -112.50), (39.05, -111.95), (40.20, -111.65),  # via Beaver, Nephi, Provo
             (40.78, -111.92), (41.50, -111.90), (42.00, -112.00)],  # SLC + north
    "I-70": [(38.50, -112.40), (38.65, -112.05), (38.78, -111.20),  # Cove Fort east
             (38.95, -110.40), (38.99, -109.85), (39.00, -109.05)],  # to Green River, into CO
    "I-80": [(40.78, -113.10), (40.78, -111.92), (40.85, -111.65),  # west to SLC east
             (40.95, -111.30), (41.00, -110.50)],
    "I-84": [(41.78, -112.27), (41.55, -111.90), (41.20, -111.75)],   # I-15 to ID
}

# ---------- 4. Distance helpers ----------
def haversine_miles(lat1, lon1, lat2, lon2):
    R = 3958.8  # Earth radius in miles
    lat1, lat2 = math.radians(lat1), math.radians(lat2)
    dlat = lat2 - lat1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def min_distance(plat, plon, points):
    return min(haversine_miles(plat, plon, lat, lon) for lat, lon in points)

# Distance to nearest major airport (SLC, LAS, PHX) per park
major_airports = [(a[1], a[2]) for a in AIRPORTS if a[3] == "major"]
all_airports = [(a[1], a[2]) for a in AIRPORTS]
# Concatenate all interstate waypoints
all_interstate_points = []
for line in INTERSTATES.values():
    all_interstate_points.extend(line)

parks_df["miles_to_major_airport"] = parks_df.apply(
    lambda r: min_distance(r.lat, r.lon, major_airports), axis=1)
parks_df["miles_to_any_airport"] = parks_df.apply(
    lambda r: min_distance(r.lat, r.lon, all_airports), axis=1)
parks_df["miles_to_interstate"] = parks_df.apply(
    lambda r: min_distance(r.lat, r.lon, all_interstate_points), axis=1)

# ---------- 5. Attach 2024 visitation ----------
nps = pd.read_csv(DATA / "nps_annual_1979_2024.csv")
state = pd.read_csv(DATA / "utah_state_parks_annual.csv")
nps_unit_to_label = {
    "ARCH": "Arches NP", "BRCA": "Bryce Canyon NP", "CANY": "Canyonlands NP",
    "CARE": "Capitol Reef NP", "ZION": "Zion NP",
    "GLCA": "Glen Canyon NRA", "NABR": "Natural Bridges NM", "CEBR": "Cedar Breaks NM",
    "DINO": "Dinosaur NM", "HOVE": "Hovenweep NM", "RABR": "Rainbow Bridge NM",
    "TICA": "Timpanogos Cave NM", "GOSP": "Golden Spike NHS", "GRCA": "Grand Canyon NP",
}
nps2024 = (nps[nps["year"] == 2024]
           .assign(label=lambda d: d["park_code"].map(nps_unit_to_label))
           .set_index("label")["visits"])
state2024 = (state[state["fy_end_year"] == 2024]
             .assign(label=lambda d: d["park"].str.replace(" State Park", " SP", regex=False))
             .set_index("label")["annual_visits"])

def lookup_visits(label):
    if label in nps2024.index:
        return int(nps2024[label])
    if label in state2024.index:
        return int(state2024[label])
    # Hidden gems don't have visit data
    return None

parks_df["visits_2024"] = parks_df["park"].apply(lookup_visits)
print("Park access summary:")
print(parks_df[["park", "tier", "visits_2024",
                "miles_to_major_airport", "miles_to_any_airport",
                "miles_to_interstate"]].to_string(index=False))

# ---------- 6. Build Plotly map ----------
# Tier-based marker styling
tier_symbols = {"Mighty 5": "circle", "Lesser NPS": "circle",
                "Nearby NPS": "circle", "State Park": "circle",
                "Hidden Gem": "diamond"}

# Bubble size from visits — log-scaled (with a fixed size for hidden gems = visits unknown)
def bubble_size(v):
    if v is None or v <= 0:
        return 6  # for hidden gems
    # log scale: 10K -> ~8, 100K -> ~14, 1M -> ~22, 5M -> ~32
    return float(max(5, min(40, 5 + 6 * math.log10(v / 1e3))))

parks_df["size"] = parks_df["visits_2024"].apply(bubble_size)

fig = go.Figure()

# Interstate lines (drawn first so markers appear on top)
for name, pts in INTERSTATES.items():
    lats, lons = zip(*pts)
    fig.add_trace(go.Scattergeo(
        lat=lats, lon=lons, mode="lines",
        line=dict(width=2.5, color="#4a90e2"),
        name=name, hoverinfo="name",
        showlegend=True, legendgroup="interstates",
    ))

# Parks bubbles by tier (each tier as its own trace so the legend can toggle)
tier_colors_for_legend = {
    "Mighty 5": "#D62728",
    "Lesser NPS": "#2CA02C",
    "Nearby NPS": "#A0522D",
    "State Park": "#FF1493",
    "Hidden Gem": "#9467BD",
}
for tier in ["Mighty 5", "Nearby NPS", "Lesser NPS", "State Park", "Hidden Gem"]:
    sub = parks_df[parks_df["tier"] == tier]
    text = sub.apply(lambda r: (
        f"<b>{r.park}</b><br>"
        f"Tier: {r.tier}<br>"
        f"2024 visits: {f'{int(r.visits_2024):,}' if pd.notna(r.visits_2024) else 'n/a'}<br>"
        f"Miles to nearest major airport (SLC/LAS/PHX): {r.miles_to_major_airport:.0f}<br>"
        f"Miles to any airport: {r.miles_to_any_airport:.0f}<br>"
        f"Miles to nearest interstate: {r.miles_to_interstate:.0f}"
    ), axis=1)
    fig.add_trace(go.Scattergeo(
        lat=sub["lat"], lon=sub["lon"],
        mode="markers",
        marker=dict(
            size=sub["size"],
            color=sub["miles_to_major_airport"],
            cmin=0, cmax=300,
            colorscale="RdYlGn_r",  # green=close, red=far
            showscale=(tier == "Mighty 5"),  # only the first one shows the scale
            colorbar=dict(title=dict(text="Miles to<br>nearest<br>major airport",
                                     font=dict(size=11)),
                          x=1.02, y=0.78, yanchor="middle",
                          len=0.42, thickness=14,
                          tickfont=dict(size=10)),
            line=dict(width=1, color="#333"),
            symbol=tier_symbols.get(tier, "circle"),
        ),
        text=text, hovertemplate="%{text}<extra></extra>",
        name=tier, legendgroup=tier,
    ))

# Airport markers
maj = airports_df[airports_df["size"] == "major"]
reg = airports_df[airports_df["size"] == "regional"]
fig.add_trace(go.Scattergeo(
    lat=maj["lat"], lon=maj["lon"], mode="markers+text",
    marker=dict(size=14, color="black", symbol="square"),
    text=maj["airport"].str.split(" — ").str[0],
    textposition="top center", textfont=dict(size=10, color="black", family="Arial Black"),
    name="Major airport", legendgroup="airports",
    hovertext=maj["airport"], hoverinfo="text",
))
fig.add_trace(go.Scattergeo(
    lat=reg["lat"], lon=reg["lon"], mode="markers+text",
    marker=dict(size=9, color="grey", symbol="square-open"),
    text=reg["airport"].str.split(" — ").str[0],
    textposition="top center", textfont=dict(size=9, color="#444"),
    name="Regional airport", legendgroup="airports",
    hovertext=reg["airport"], hoverinfo="text",
))

fig.update_geos(
    # Mercator respects lataxis/lonaxis ranges (Albers USA does not).
    projection_type="mercator",
    showland=True, landcolor="#FAFAF5",
    showocean=True, oceancolor="#EAF2F8",
    showlakes=True, lakecolor="#EAF2F8",
    showsubunits=True, subunitcolor="#888", subunitwidth=0.8,
    showcountries=True, countrycolor="#666", countrywidth=1.0,
    showcoastlines=True, coastlinecolor="#666",
    # Tight bounds on Utah + LAS to the SW + Grand Canyon to the south
    lataxis_range=[34.5, 42.3],
    lonaxis_range=[-115.7, -108.5],
)
fig.update_layout(
    title=dict(
        text="<b>Utah Outdoor Recreation — Visitation vs Ease of Access</b><br>"
             "<sub>Bubble size = 2024 visits (log-scaled). Bubble color = miles to nearest "
             "major airport (green = close, red = remote). "
             "Hidden gems use diamonds with fixed size (no formal visit data).</sub>",
        x=0.5, xanchor="center", font=dict(size=15),
    ),
    height=820, margin=dict(l=20, r=200, t=110, b=20),
    # Colorbar lives at y=0.78 (set in the trace); legend lives below it.
    legend=dict(x=1.02, y=0.28, xanchor="left", yanchor="middle",
                bgcolor="rgba(255,255,255,0.92)",
                bordercolor="#CCC", borderwidth=1,
                font=dict(size=11)),
    template="plotly_white",
)

out_html = VIZ / "utah_parks_access_map.html"
fig.write_html(str(out_html), include_plotlyjs="cdn")
print(f"\nWrote interactive map: {out_html} ({out_html.stat().st_size / 1024:.0f} KB)")

# Save the underlying data table
out_csv = DATA / "park_access_distances.csv"
parks_df.to_csv(out_csv, index=False)
print(f"Wrote data: {out_csv}")

# Quick stats: correlation between distance and visits
m5_lesser_sp = parks_df.dropna(subset=["visits_2024"])
print(f"\nCorrelation: 2024 visits vs miles to nearest major airport "
      f"(n={len(m5_lesser_sp)}):")
print(f"  Pearson r = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_major_airport']):+.3f}")
print(f"  Spearman rho = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_major_airport'], method='spearman'):+.3f}")
print(f"\nCorrelation: 2024 visits vs miles to nearest ANY airport "
      f"(includes regional):")
print(f"  Pearson r = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_any_airport']):+.3f}")
print(f"  Spearman rho = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_any_airport'], method='spearman'):+.3f}")
print(f"\nCorrelation: 2024 visits vs miles to nearest interstate:")
print(f"  Pearson r = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_interstate']):+.3f}")
print(f"  Spearman rho = {m5_lesser_sp['visits_2024'].corr(m5_lesser_sp['miles_to_interstate'], method='spearman'):+.3f}")
